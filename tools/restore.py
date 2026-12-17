"""Build and verify the local compatibility APK with Android SDK Build Tools."""

import argparse
import getpass
import hashlib
import os
import shutil
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

from patch_apk import MANIFEST, build, target_value_offset, verify


ORIGINAL_SHA256 = '2454eea3dfbaa2eff1ee7542b6ba4927256ca83949cde764d2d8433d362bce10'
MACHINES = {3: 'x86', 40: 'ARM', 62: 'x86-64', 183: 'AArch64'}


def sha256(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def require_original(path):
    if sha256(path) != ORIGINAL_SHA256:
        raise ValueError('The input hash does not match the preserved Mountain Goat Mountain 1.4.6 APK')


def inspect(path):
    print(f'SHA-256 {sha256(path)}')
    with zipfile.ZipFile(path) as archive:
        if bad_entry := archive.testzip():
            raise ValueError(f'ZIP CRC check failed for {bad_entry}')
        offset, target_sdk = target_value_offset(archive.read(MANIFEST))
        print(f'targetSdkVersion {target_sdk} at manifest byte {offset}')
        for name in sorted(archive.namelist()):
            if not (name.startswith('lib/') and name.endswith('.so')):
                continue
            with archive.open(name) as library:
                header = library.read(20)
            if len(header) != 20 or header[:4] != b'\x7fELF' or header[4] not in (1, 2) or header[5] not in (1, 2):
                raise ValueError(f'Invalid ELF header in {name}')
            machine = struct.unpack_from('<H' if header[5] == 1 else '>H', header, 18)[0]
            bits = 32 if header[4] == 1 else 64
            print(f'{name}  ELF{bits} {MACHINES.get(machine, machine)}')


class BuildTools:
    def __init__(self, directory):
        self.zipalign = directory.resolve() / ('zipalign.exe' if os.name == 'nt' else 'zipalign')
        self.signer = directory.resolve() / 'lib' / 'apksigner.jar'
        for tool in (self.zipalign, self.signer):
            if not tool.is_file():
                raise FileNotFoundError(f'Android SDK Build Tools file missing: {tool}')

    def apksigner(self, *args, password=None):
        secret_input = None if password is None else password + '\n'
        subprocess.run(['java', '-jar', str(self.signer), *map(str, args)],
                       input=secret_input, text=True, check=True)

    def align(self, *args):
        subprocess.run([str(self.zipalign), *map(str, args)], check=True)

    def verify(self, original, signed):
        verify(original, signed)
        self.align('-c', '-P', '16', '4', signed)
        self.apksigner('verify', '--verbose', signed)


def restore(args, tools):
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f'Output already exists: {output}')
    if not args.keystore.is_file():
        raise FileNotFoundError(f'Signing keystore missing: {args.keystore}')
    tools.apksigner('verify', args.original)
    password = os.environ.get('RESURRECTION_KEYSTORE_PASSWORD')
    if password is None:
        password = getpass.getpass('PKCS12 keystore password: ')
    if not password or '\n' in password or '\r' in password:
        raise ValueError('Provide a non-empty, single-line keystore password')

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.resurrection-', dir=output.parent) as temporary:
        work = Path(temporary)
        unsigned = work / 'unsigned.apk'
        aligned = work / 'aligned.apk'
        signed = work / 'signed.apk'
        build(args.original, unsigned)
        tools.align('-P', '16', '-f', '4', unsigned, aligned)
        tools.apksigner('sign', '--ks', args.keystore.resolve(), '--ks-key-alias', args.alias,
                        '--ks-pass', 'stdin', '--v1-signing-enabled', 'true',
                        '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                        '--v4-signing-enabled', 'false', '--out', signed, aligned, password=password)
        tools.verify(args.original, signed)
        with output.open('xb') as destination:
            try:
                with signed.open('rb') as verified_apk:
                    shutil.copyfileobj(verified_apk, destination)
                destination.flush()
            except OSError:
                destination.close()
                output.unlink()
                raise
    print(f'Wrote {output}')
    print(f'SHA-256 {sha256(output)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('inspect', help='read target SDK, CRC and native ABIs').add_argument('apk', type=Path)
    for name in ('build', 'verify'):
        command = commands.add_parser(name)
        command.add_argument('original', type=Path)
        command.add_argument('output', type=Path)
        command.add_argument('--build-tools', required=True, type=Path)
        if name == 'build':
            command.add_argument('--keystore', required=True, type=Path)
            command.add_argument('--alias', default='goat-local')
    args = parser.parse_args()
    try:
        if args.command == 'inspect':
            inspect(args.apk)
            return
        require_original(args.original)
        tools = BuildTools(args.build_tools)
        if args.command == 'build':
            restore(args, tools)
        else:
            tools.verify(args.original, args.output)
    except (OSError, ValueError, struct.error, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
