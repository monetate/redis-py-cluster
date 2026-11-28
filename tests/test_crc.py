# -*- coding: utf-8 -*-

# python std lib
import random

# rediscluster imports
from rediscluster.crc import crc16
from rediscluster.nodemanager import NodeManager


def _crc16_xmodem_bitwise(data):
    """
    Bit-at-a-time CRC-16/XMODEM (poly 0x1021, init 0, no reflection, no final xor), the
    checksum the Redis Cluster spec uses for key slots. Written from the definition, so it
    checks crc16 without sharing any code or tables with it.
    """
    crc = 0
    for byte in bytearray(data):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xffff
    return crc


def test_crc16_spec_check_value():
    """
    The Redis Cluster spec gives 0x31C3 as the CRC16 of "123456789".
    """
    assert crc16(b"123456789") == 0x31C3


def test_crc16_empty():
    assert crc16(b"") == 0


def test_crc16_matches_definition():
    """
    Every byte value, and random keys of 1 to 119 bytes, match the definition.
    """
    rng = random.Random(16384)
    samples = [bytes(bytearray([b])) for b in range(256)]
    samples += [bytes(bytearray(rng.randrange(256) for _ in range(rng.randrange(1, 120)))) for _ in range(2000)]
    for data in samples:
        assert crc16(data) == _crc16_xmodem_bitwise(data), data


def test_keyslot_uses_crc16():
    """
    Slots of known keys, including hash tags and non-ascii bytes.
    """
    n = NodeManager([{}])
    assert n.keyslot("123456789") == 0x31C3 % 16384
    assert n.keyslot("foo") == 12182
    assert n.keyslot("{user1000}.following") == n.keyslot("{user1000}.followers")
    assert n.keyslot(u"\u00e9t\u00e9") == _crc16_xmodem_bitwise(u"\u00e9t\u00e9".encode("utf-8")) % 16384
