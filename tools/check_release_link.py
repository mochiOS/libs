"""Cross-link an existing library using the probe and compiler in the pinned builder."""
import json
import os
from pathlib import Path
import sys

# The container image supplies these exact, versioned validation functions.
sys.path.insert(0, '/opt/libs')
from container_build import command, safe_sdk_path, validate_elf


def link(sdk, prefix, work, probe_project):
    metadata = json.loads((sdk / 'sdk.json').read_text())
    spec = json.loads((work / 'recipe.json').read_text())
    sysroot = safe_sdk_path(sdk, metadata['sysroot'])
    toolchain = safe_sdk_path(sdk, metadata['cmake_toolchain'])
    env = dict(os.environ, PKG_CONFIG_PATH='', PKG_CONFIG_SYSROOT_DIR=str(prefix),
               PKG_CONFIG_LIBDIR=f'{prefix}/usr/lib/pkgconfig:{prefix}/usr/share/pkgconfig')
    command(['cmake', '-G', 'Ninja', '-S', probe_project, '-B', work / 'link',
             f'-DCMAKE_TOOLCHAIN_FILE={toolchain}', f'-DCMAKE_FIND_ROOT_PATH={prefix};{sysroot}',
             '-DCMAKE_SKIP_RPATH=ON', f'-DLIBRARY_PREFIX={prefix}', f'-DLIBRARY_PROBE={work}/probe.c',
             '-DLIBRARY_LINKS=' + ';'.join(spec['link_libraries']),
             '-DLIBRARY_PKGCONFIG=' + ';'.join(spec.get('pkg_config_modules', []))], env)
    command(['cmake', '--build', work / 'link', '--target', 'library_probe'], env)
    validate_elf(work / 'link/library_probe')


if __name__ == '__main__':
    link(Path('/sdk'), Path('/deps'), Path('/work'), Path('/opt/libs/probe'))
