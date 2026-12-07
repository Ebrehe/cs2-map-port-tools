"""Make an unattended copy of Valve's CS2 map import script.

game/csgo/import_scripts/import_map_community.py waits for Enter/Esc before it starts, and stops at the first failing
command.  The copy written next to it (import_map_noprompt.py, so it still finds utils/):
  - skips the keypress prompt,
  - runs every command and logs the ones that fail to import_failed_commands.txt instead of stopping,
  - reads the <map>_refs.txt / _mdl_lst.txt / _new_refs.txt names source1import writes for a plain (non-prefab) map.
Usage: make_noprompt_import.py [CS2_DIR]
Then: cd <CS2>/game/csgo/import_scripts
      python import_map_noprompt.py <s1 game dir> <s1 content dir> "<CS2>/game/csgo" <addon> <map>.vmf"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs2paths

d = os.path.join(sys.argv[1] if len(sys.argv) > 1 else cs2paths.cs2_dir(), 'game', 'csgo', 'import_scripts')
t = open(os.path.join(d, 'import_map_community.py'), encoding='utf-8-sig').read()

RUN = '''import subprocess as _sp
_failed = []
def _run( cmd, errorCallback = None ):
	print( "- Running Command: " + cmd, flush=True )
	rc = _sp.call( cmd, shell=True )
	if rc != 0:
		_failed.append( cmd )
		print( "!! FAILED (%d): %s" % ( rc, cmd ), flush=True )
		with open( os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), "import_failed_commands.txt" ), "a" ) as _f:
			_f.write( cmd + "\\n" )
utl.RunCommand = _run
'''
a = 'from utils import utlc as utl\n'
assert a in t
t = t.replace(a, a + RUN, 1)

s = t.index('utl.print_color( "WARNING - this script will potentially overwrite')
e = t.index('utl.Error( "...aborting" )', s)
e = t.index('\n', e) + 1
t = t[:s] + t[e:]

for x in ('_prefab_compile_new_refs.txt', '_prefab_refs.txt', '_prefab_mdl_lst.txt', '_prefab_new_refs.txt'):
    t = t.replace('+ mapname + "%s"' % x, '+ mapname + "%s"' % x.replace('_prefab', '', 1))
out = os.path.join(d, 'import_map_noprompt.py')
open(out, 'w', encoding='utf-8').write(t)
print('wrote', out)
