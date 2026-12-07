"""Update the content of an existing Workshop item through the logged-in Steam client (Steamworks ISteamUGC), the same
call the CS2 Workshop Manager makes.  Only the content folder and a change note are set: title, description, preview
and visibility stay as they are.
The item must already exist (publish it once with the Workshop Manager) and Steam must be running, logged in
as its owner.
Usage: ws_update.py PUBLISHED_ID CONTENT_FOLDER "change note" """
import ctypes as C, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs2paths
pid, folder, note = int(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
os.environ['SteamAppId'] = '730'
os.environ['SteamGameId'] = '730'
dll = C.CDLL(cs2paths.cs2_bin('steam_api64.dll'))
err = C.create_string_buffer(1024)
dll.SteamAPI_InitFlat.restype = C.c_int
dll.SteamAPI_InitFlat.argtypes = [C.c_char_p]
r = dll.SteamAPI_InitFlat(err)
if r != 0:
    sys.exit('SteamAPI init failed %d %s' % (r, err.value))
dll.SteamAPI_SteamUGC_v021.restype = C.c_void_p
dll.SteamAPI_SteamUtils_v010.restype = C.c_void_p
ugc, utils = dll.SteamAPI_SteamUGC_v021(), dll.SteamAPI_SteamUtils_v010()
f = dll.SteamAPI_ISteamUGC_StartItemUpdate; f.restype = C.c_uint64; f.argtypes = [C.c_void_p, C.c_uint32, C.c_uint64]
h = f(ugc, 730, pid)
f = dll.SteamAPI_ISteamUGC_SetItemContent; f.restype = C.c_bool; f.argtypes = [C.c_void_p, C.c_uint64, C.c_char_p]
if not f(ugc, h, folder.encode()):
    sys.exit('SetItemContent failed')
f = dll.SteamAPI_ISteamUGC_SubmitItemUpdate; f.restype = C.c_uint64; f.argtypes = [C.c_void_p, C.c_uint64, C.c_char_p]
call = f(ugc, h, note.encode())
print('submitted, call', call, flush=True)
done = dll.SteamAPI_ISteamUtils_IsAPICallCompleted; done.restype = C.c_bool; done.argtypes = [C.c_void_p, C.c_uint64, C.POINTER(C.c_bool)]
prog = dll.SteamAPI_ISteamUGC_GetItemUpdateProgress; prog.restype = C.c_int; prog.argtypes = [C.c_void_p, C.c_uint64, C.POINTER(C.c_uint64), C.POINTER(C.c_uint64)]
res = dll.SteamAPI_ISteamUtils_GetAPICallResult; res.restype = C.c_bool; res.argtypes = [C.c_void_p, C.c_uint64, C.c_void_p, C.c_int, C.c_int, C.POINTER(C.c_bool)]
failed = C.c_bool(False)
last = 0
while not done(utils, call, C.byref(failed)):
    dll.SteamAPI_RunCallbacks()
    a, b = C.c_uint64(), C.c_uint64()
    st = prog(ugc, h, C.byref(a), C.byref(b))
    if time.time() - last > 15:
        print('status', st, a.value, '/', b.value, flush=True); last = time.time()
    time.sleep(0.5)


class SubmitItemUpdateResult_t(C.Structure):   # k_iCallback = 3404
    _fields_ = [('m_eResult', C.c_int32), ('m_bUserNeedsToAcceptWorkshopLegalAgreement', C.c_bool), ('m_nPublishedFileId', C.c_uint64)]


out = SubmitItemUpdateResult_t()
ok = res(utils, call, C.byref(out), C.sizeof(out), 3404, C.byref(failed))
print('result ok=%s failed=%s EResult=%d legal=%s id=%d' % (ok, failed.value, out.m_eResult, out.m_bUserNeedsToAcceptWorkshopLegalAgreement, out.m_nPublishedFileId), flush=True)
dll.SteamAPI_Shutdown()
sys.exit(0 if ok and out.m_eResult == 1 else 1)
