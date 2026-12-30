"""Cross-build backends. Target programs are never used as configure/build helpers."""
from pathlib import Path
import shutil
import subprocess

from build_jobs import build_jobs


def invoke(argv, env, cwd=None):
    """Run fixed argv without a shell and propagate the original failing command."""
    print('+ ' + ' '.join(map(str, argv)), flush=True)
    subprocess.run(list(map(str, argv)), env=env, cwd=cwd, check=True)


def cross_file(sdk, sysroot, dependencies, destination):
    """Describe the real mochiOS ABI, isolating pkg-config and forbidding target execution."""
    def value(item):
        text = str(item)
        if any(char in text for char in ['\n', '\r', '\0']) or "'''" in text:
            raise ValueError('Path cannot be represented in a Meson machine file')
        return ("'''" + text + "'''") if "'" in text else ("'" + text + "'")
    text = '[binaries]\n'
    for name, path in [('c', sdk/'bin/mochios-cc'), ('cpp', sdk/'bin/mochios-c++'),
                       ('ar', sdk/'host/bin/ar'), ('strip', sdk/'host/bin/strip'),
                       ('pkg-config', Path('/usr/bin/pkg-config'))]:
        text += f'{name} = {value(path)}\n'
    text += "[host_machine]\nsystem = 'mochios'\ncpu_family = 'x86_64'\ncpu = 'x86_64'\nendian = 'little'\n"
    # Meson's sys_root controls pkg-config prefix rewriting. The SDK compiler
    # already selects the OS sysroot; third-party .pc files belong to /deps.
    text += '[properties]\nneeds_exe_wrapper = true\nsys_root = ' + value(dependencies) + '\n'
    text += 'pkg_config_libdir = [' + ', '.join(value(dependencies/p) for p in ['usr/lib/pkgconfig', 'usr/share/pkgconfig']) + ']\n'
    text += '[built-in options]\n'
    for language in ['c', 'cpp']:
        flags = ['-I'+str(dependencies/'usr/include'), '-ffile-prefix-map=/work=/build', '-ffile-prefix-map=/source=/src']
        text += language + '_args = ' + '[' + ', '.join(value(flag) for flag in flags) + ']' + '\n'
        text += language + '_link_args = ' + '[' + value('-L'+str(dependencies/'usr/lib')) + ']' + '\n'
    destination.write_text(text)
    return destination


def apply_overlays(recipe, source, assets):
    """Copy reviewed port files, refusing escapes and stale/upstream collisions."""
    for original, relative in recipe.get('overlays', {}).items():
        for value in (original, relative):
            if not isinstance(value,str) or not value or Path(value).is_absolute() or '..' in Path(value).parts or '\\' in value:
                raise ValueError('Invalid source overlay path')
        selected=assets/original
        destination=source/relative
        if not selected.resolve().is_relative_to(assets.resolve()) or not selected.is_file():
            raise ValueError('Source overlay escapes recipe assets')
        if not destination.resolve().is_relative_to(source.resolve()):
            raise ValueError('Source overlay escapes disposable source')
        if destination.exists() or destination.is_symlink():
            raise ValueError('Source overlay collides with existing source; use a fresh tree')
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(selected,destination)


def build(recipe, source, work, sdk, sysroot, dependencies, common, env):
    """Build into one private prefix; SDK import checks and caller ELF/link probes remain mandatory."""
    backend = recipe['backend']
    build = work/'build'
    stage = work/'stage'
    if backend == 'autotools' and recipe.get('bootstrap') == 'autoreconf':
        invoke(['autoreconf', '--install'], env, cwd=source)
    for patch in recipe.get('patches', []):
        invoke(['patch', '--batch', '--fuzz=0', '-p1', '-i', work/'recipe-assets'/patch], env, cwd=source)
    apply_overlays(recipe,source,work/'recipe-assets')
    source = source/recipe.get('subdirectory', '.')
    jobs = str(build_jobs())
    if backend == 'cmake':
        options = [f'-D{name}=' + (('ON' if value else 'OFF') if isinstance(value, bool) else str(value))
                   for name, value in recipe['options'].items()]
        invoke(['cmake', '-S', source, '-B', build, *common, '-DCMAKE_INSTALL_PREFIX=/usr',
                '-DCMAKE_INSTALL_LIBDIR=lib', '-DCMAKE_POSITION_INDEPENDENT_CODE=ON', '-DBUILD_SHARED_LIBS=ON', *options], env)
        invoke(['cmake', '--build', build, '--parallel', jobs], env)
    elif backend == 'meson':
        cross = cross_file(sdk, sysroot, dependencies, work/'meson-cross.ini')
        options = [f'-D{name}=' + (str(value).lower() if isinstance(value, bool) else str(value)) for name, value in recipe['options'].items()]
        invoke(['meson', 'setup', build, source, '--cross-file', cross, '--wrap-mode=nodownload',
                '--prefix=/usr', '--libdir=lib', '--buildtype=release', '--default-library=shared', '-Db_lundef=false', *options], env)
        invoke(['meson', 'compile', '-C', build, '-j', jobs], env)
    elif backend == 'autotools':
        build.mkdir(exist_ok=True)
        env = dict(env, **{name: str(sdk/path) for name, path in {
            'CC':'bin/mochios-cc', 'CXX':'bin/mochios-c++', 'AR':'host/bin/ar', 'RANLIB':'host/bin/ranlib',
            'NM':'host/bin/nm', 'STRIP':'host/bin/strip', 'READELF':'host/bin/readelf', 'LD':'host/bin/ld.lld'}.items()})
        env.update(CFLAGS='-O2 -fPIC -ffile-prefix-map=/work=/build -ffile-prefix-map=/source=/src',
                   CXXFLAGS='-O2 -fPIC -ffile-prefix-map=/work=/build -ffile-prefix-map=/source=/src',
                   CPPFLAGS='-I'+str(dependencies/'usr/include'), LDFLAGS='-L'+str(dependencies/'usr/lib'))
        invoke([source/'configure', '--host=x86_64-unknown-mochios', '--build=x86_64-pc-linux-gnu',
                '--prefix=/usr', '--libdir=/usr/lib', '--enable-shared', '--disable-static', *recipe['configure']], env, cwd=build)
        targets = recipe.get('build_targets', [])
        subdirs = recipe.get('build_subdirs', [])
        if targets or not subdirs: invoke(['make', '-j' + jobs, *targets], env, cwd=build)
        for directory in subdirs: invoke(['make', '-C', directory, '-j' + jobs], env, cwd=build)
    else:
        raise ValueError('Unsupported build backend')
    if stage.is_symlink(): raise ValueError('Invalid install root')
    if stage.exists(): shutil.rmtree(stage)
    install_env = dict(env, DESTDIR=str(stage))
    if backend == 'cmake': invoke(['cmake', '--install', build], install_env)
    elif backend == 'meson':
        invoke(['meson', 'install', '-C', build, '--no-rebuild', '--tags', ','.join(recipe['install_tags'])], install_env)
    else:
        for directory in recipe.get('install_subdirs', ['.']):
            invoke(['make', '-C', directory, 'install'], install_env, cwd=build)
        for original, target in recipe.get('install_headers', {}).items():
            path = stage/target; path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(build/original, path)
