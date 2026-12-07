"""Shared paths and names for the port tools.

  CS2_DIR    Counter-Strike 2 install folder (the one holding game/ and content/).
             If unset, it is looked up in Steam's libraryfolders.vdf.
  S2V_CLI    Source2Viewer-CLI executable (https://github.com/ValveResourceFormat/ValveResourceFormat).
             Default: Source2Viewer-CLI on PATH.
  PORT_TAG   Short name used for generated files and entity names (particles/<tag>/..., <tag>_fill_1).
             Default: "port".
"""
import os, re, shutil

APP_DIR = 'Counter-Strike Global Offensive'


def _steam_roots():
    roots = []
    try:
        import winreg
        for hive, key in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam'),
                          (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam')):
            try:
                with winreg.OpenKey(hive, key) as k:
                    for name in ('SteamPath', 'InstallPath'):
                        try:
                            roots.append(winreg.QueryValueEx(k, name)[0])
                        except OSError:
                            pass
            except OSError:
                pass
    except ImportError:
        pass
    roots += [r'C:\Program Files (x86)\Steam', os.path.expanduser('~/.steam/steam')]
    return roots


def cs2_dir():
    d = os.environ.get('CS2_DIR')
    if d:
        return d
    for root in _steam_roots():
        vdf = os.path.join(root, 'steamapps', 'libraryfolders.vdf')
        libs = [root]
        if os.path.exists(vdf):
            libs += re.findall(r'"path"\s+"([^"]+)"', open(vdf, encoding='utf-8', errors='replace').read())
        for lib in libs:
            p = os.path.join(lib.replace('\\\\', '\\'), 'steamapps', 'common', APP_DIR)
            if os.path.isdir(os.path.join(p, 'game')):
                return p
    raise SystemExit('CS2 install not found: set CS2_DIR to the "%s" folder' % APP_DIR)


def cs2_bin(exe=''):
    return os.path.join(cs2_dir(), 'game', 'bin', 'win64', exe)


def s2v_cli():
    v = os.environ.get('S2V_CLI') or shutil.which('Source2Viewer-CLI') or shutil.which('Source2Viewer-CLI.exe')
    if not v:
        raise SystemExit('Source2Viewer-CLI not found: set S2V_CLI to its path')
    return v


def tag():
    return os.environ.get('PORT_TAG', 'port')
