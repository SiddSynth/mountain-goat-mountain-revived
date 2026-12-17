"""Binary Android XML patch and payload verification for version 1.4.6."""

import copy
import re
import struct
import zipfile


MANIFEST = 'AndroidManifest.xml'
ORIGINAL_TARGET = 23
RESTORED_TARGET = 24
TARGET_SDK_RESOURCE_ID = 0x01010270
RES_XML_TYPE = 0x0003
RES_XML_RESOURCE_MAP_TYPE = 0x0180
RES_XML_START_ELEMENT_TYPE = 0x0102
TYPE_INT_DEC = 0x10
NO_STRING = 0xFFFFFFFF
SIGNATURE = re.compile(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC)|SIG-[^/]+)', re.I)


def target_value_offset(manifest):
    root_kind, root_header_size, root_size = struct.unpack_from('<HHI', manifest)
    if root_kind != RES_XML_TYPE or root_size != len(manifest) or root_header_size != 8:
        raise ValueError('Unexpected binary manifest header')

    target_index = None
    matches = []
    offset = root_header_size
    while offset < root_size:
        kind, header_size, size = struct.unpack_from('<HHI', manifest, offset)
        end = offset + size
        if not 8 <= header_size <= size or end > root_size:
            raise ValueError('Invalid binary XML chunk')
        start = offset + header_size
        if kind == RES_XML_RESOURCE_MAP_TYPE:
            ids = [item[0] for item in struct.iter_unpack('<I', manifest[start:end])]
            target_index = ids.index(TARGET_SDK_RESOURCE_ID)
        elif kind == RES_XML_START_ELEMENT_TYPE and target_index is not None:
            attr_start, attr_size, attr_count = struct.unpack_from('<HHH', manifest, start + 8)
            if attr_size != 20 or start + attr_start + attr_size * attr_count > end:
                raise ValueError('Invalid binary XML attributes')
            for attr in range(start + attr_start, start + attr_start + attr_size * attr_count, attr_size):
                namespace, name, raw, value_size, _, value_type, value = struct.unpack_from('<IIIHBBI', manifest, attr)
                if name == target_index:
                    if namespace == NO_STRING or raw != NO_STRING or value_size != 8 or value_type != TYPE_INT_DEC:
                        raise ValueError('Unexpected targetSdkVersion attribute encoding')
                    matches.append((attr + 16, value))
        offset = end
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one targetSdkVersion attribute; found {len(matches)}')
    return matches[0]


def build(source, destination):
    if source.resolve() == destination.resolve():
        raise ValueError('The input APK must be preserved')
    with zipfile.ZipFile(source) as original:
        manifest = bytearray(original.read(MANIFEST))
        position, old_value = target_value_offset(manifest)
        if old_value != ORIGINAL_TARGET:
            raise ValueError(f'Unexpected original target SDK {old_value}')
        struct.pack_into('<I', manifest, position, RESTORED_TARGET)

        with zipfile.ZipFile(destination, 'w', allowZip64=False) as modified:
            for entry in original.infolist():
                if not SIGNATURE.fullmatch(entry.filename):
                    data = manifest if entry.filename == MANIFEST else original.read(entry)
                    modified.writestr(copy.copy(entry), data)


def verify(source, destination):
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(destination) as modified:
        def entries(apk):
            payload = [entry.filename for entry in apk.infolist() if not SIGNATURE.fullmatch(entry.filename)]
            if len(payload) != len(set(payload)):
                raise ValueError('Duplicate ZIP payload entries')
            return set(payload)

        payload = entries(original)
        if payload != entries(modified):
            raise ValueError('Unexpected APK payload files')
        for name in sorted(payload - {MANIFEST}):
            if original.getinfo(name).compress_type != modified.getinfo(name).compress_type:
                raise ValueError(f'Changed ZIP compression method for {name}')
            if original.read(name) != modified.read(name):
                raise ValueError(f'Changed payload for {name}')

        expected = bytearray(original.read(MANIFEST))
        position, old_value = target_value_offset(expected)
        struct.pack_into('<I', expected, position, RESTORED_TARGET)
        if old_value != ORIGINAL_TARGET or modified.read(MANIFEST) != expected:
            raise ValueError('Unexpected manifest change')
        if modified.testzip() is not None:
            raise ValueError('ZIP CRC check failed')
        print(f'Verified targetSdkVersion {old_value} -> {RESTORED_TARGET} and '
              f'{len(payload) - 1} identical payload entries')
