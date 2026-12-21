"""Package and re-read a self-contained Windows x64 output directory after a successful route test."""
import argparse
import hashlib
from pathlib import Path
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {"GameProject.exe", "FlaxEngine.dll", "FlaxEngine.CSharp.dll", "Game.CSharp.dll",
            "Content/AssetsCache.dat", "Content/head", "Content/Data_0.flaxpac", "Dotnet/LICENSE.TXT",
            "OpenAL32.dll", "nethost.dll", "Newtonsoft.Json.dll"}


def validate(log, marker):
    text = log.read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')
    if marker not in text or 'Total errors: 0' not in text or '[Error]' in text or '[Fatal]' in text:
        raise ValueError(f'Unexpected Flax log or missing {marker!r} in {log}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cook-log', required=True, type=Path)
    parser.add_argument('--test-log', required=True, type=Path)
    args = parser.parse_args()
    validate(args.cook_log, 'total assets:')
    validate(args.test_log, 'Prometheus: route passed')
    files = {f.relative_to(args.build).as_posix(): f for f in args.build.rglob('*') if f.is_file()
             and f.relative_to(args.build).parts[0] not in ('Logs', 'Cache', 'Crashes')}
    if missing := REQUIRED.difference(files):
        raise ValueError(f'Incomplete cook: {sorted(missing)}')
    if not any(k.startswith('Dotnet/shared/Microsoft.NETCore.App/') and k.endswith('/coreclr.dll') for k in files):
        raise ValueError('Missing .NET runtime')
    if {'dxgi.dll', 'd3d11.dll', 'FlaxEditor.exe'} & files.keys():
        raise ValueError('Use the original output without tool or compatibility libraries')
    if any(f.stat().st_size >= 50 * 2**20 for f in files.values()):
        raise ValueError('Check MaxPackageSizeMB before committing this game to Git')
    packages = [k for k in files if k.endswith('.flaxpac')]
    if set(packages) != {f'Content/Data_{i}.flaxpac' for i in range(len(packages))}:
        raise ValueError('Unexpected or missing package numbers')
    exe = files['GameProject.exe'].read_bytes()
    offset = struct.unpack_from('<I', exe, 0x3c)[0]
    if exe[:2] != b'MZ' or struct.unpack_from('<4sH', exe, offset) != (b'PE\0\0', 0x8664) or \
            struct.unpack_from('<H', exe, offset+24)[0] != 0x20b:
        raise ValueError('Expected PE32+ for x86-64')
    files.update({'CREDITS.md': ROOT / 'Docs/CREDITS.md', 'LICENSE-OpenSans.txt': ROOT / 'tools/art/LICENSE-OpenSans.txt',
                  'README.txt': ROOT / 'Docs/PLAY.txt', 'TERMS.txt': ROOT / 'Docs/TERMS.txt'})
    if args.build.resolve() in args.output.resolve().parents:
        raise ValueError('Choose an output path outside the game folder')
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(args.output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=3) as archive:
        for name, file in sorted(files.items()):
            archive.write(file, name)
    with zipfile.ZipFile(args.output) as archive:
        if corrupt := archive.testzip():
            raise ValueError('Corrupt entry: '+corrupt)
    with args.output.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    print(f'{args.output.name}  {len(files)} files  {args.output.stat().st_size} bytes  SHA256 {digest}')


if __name__ == '__main__':
    main()
