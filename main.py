'''
███████╗██╗██╗   ██╗ █████╗ ███╗   ███╗
██╔════╝██║╚██╗ ██╔╝██╔══██╗████╗ ████║
███████╗██║ ╚████╔╝ ███████║██╔████╔██║
╚════██║██║  ╚██╔╝  ██╔══██║██║╚██╔╝██║
███████║██║   ██║   ██║  ██║██║ ╚═╝ ██║
╚══════╝╚═╝   ╚═╝   ╚═╝  ╚═╝╚═╝     ╚═╝
      SIYAM TOOL  ::  v9.4  (lite mreg / no-otp / termux)
'''

import argparse
import csv
import json
import os
import platform
import random
import re
import shutil
import struct
import sys
import textwrap
import threading
import time
from urllib.parse import quote, unquote

def _tw():
    try:
        return max(30, min(shutil.get_terminal_size((50, 24)).columns - 6, 46))
    except Exception:
        return 40

WIDTH = _tw()
NOCOLOR = bool(os.environ.get('NO_COLOR')) or not sys.stdout.isatty()

def _c(code):
    if NOCOLOR:
        return ''
    return code

R, B, DIM = _c('\x1b[0m'), _c('\x1b[1m'), _c('\x1b[2m')
GOLD = _c('\x1b[38;5;220m')
AMBER = _c('\x1b[38;5;214m')
BRIGHT = _c('\x1b[38;5;226m')
BRONZE = _c('\x1b[38;5;178m')
DEEP = _c('\x1b[38;5;137m')
CREAM = _c('\x1b[38;5;230m')
WHEAT = _c('\x1b[38;5;223m')
OKGOLD = _c('\x1b[38;5;227m')
BURNT = _c('\x1b[38;5;202m')
CY, MG, YL = GOLD, AMBER, BRIGHT
GR, RD, BL, WH, GY = OKGOLD, BURNT, BRONZE, WHEAT, DEEP
os.system('')
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass
ARCH_BITS = struct.calcsize('P') * 8
IS_64BIT = ARCH_BITS == 64
MACHINE = (platform.machine() or 'unknown').lower()
IS_TERMUX = 'com.termux' in os.environ.get('PREFIX', '')
BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE, 'siyam_config.json')
ACCOUNTS = os.path.join(BASE, 'siyam_accounts.txt')
ACCOUNTS_J = os.path.join(BASE, 'siyam_accounts.jsonl')
DONE_FILE = os.path.join(BASE, 'siyam_done.txt')
EXPORT_FILE = os.path.join(BASE, 'siyam_export.csv')
LOGIN_SHEET = os.path.join(BASE, 'siyam_login_sheet.csv')
PENDING = os.path.join(BASE, 'siyam_pending.json')
DEBUG_LOG = os.path.join(BASE, 'siyam_debug.log')
DEBUG_HTML = os.path.join(BASE, 'siyam_debug.html')
PROXY_FILE = os.path.join(BASE, 'proxies.txt')
COOKIE_FILE = os.path.join(BASE, 'base_cookies.txt')
LOCAL_SAVE = os.path.join(BASE, 'siyam_success.txt')
SUCCESS_NAME = 'NEW_ACCOUNT_SUCCESS.txt'
SAVE_NAME = 'SIYAM_ACCOUNTS.txt'
DL_DIRS = '/sdcard/Download', '/storage/emulated/0/Download', os.path.expanduser('~/storage/downloads'), '/sdcard'

def storage_dir():
    for d in DL_DIRS:
        try:
            if os.path.isdir(d) and os.access(d, os.W_OK):
                return d
        except Exception:
            continue
    return BASE

def storage_file():
    return os.path.join(storage_dir(), SAVE_NAME)

def success_path():
    return os.path.join(storage_dir(), SUCCESS_NAME)

def _scan(p):
    try:
        os.system('am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file://%s >/dev/null 2>&1' % p)
    except Exception:
        pass

def autosave(r):
    '''number|uid|pass -> phone storage (Download) + local copy.'''

    num = re.sub('\\D', '', str(r.get('phone') or ''))
    uid = (r.get('uid') or '').strip()
    pw = (r.get('pass') or r.get('password') or '').strip()
    if not num or not uid or not pw:
        return None
    line = f'+{num!s}|{uid!s}|{pw!s}\n'
    saved = None
    for path in storage_file(), LOCAL_SAVE:
        try:
            seen = False
            if os.path.exists(path):
                with open(path, encoding='utf-8', errors='ignore') as f:
                    for l in f:
                        if not l.split('|', 1)[0].strip() == '+' + num:
                            continue
                        seen = True
                        break
        except Exception as e:
            dlog('autosave %s' % type(e).__name__)
            continue
        if seen:
            saved = saved or path
            continue
        try:
            with open(path, 'a', encoding='utf-8') as f:
                f.write(line)
                f.flush()
            _chmod600(path)
            saved = saved or path
        except Exception as e:
            dlog('autosave %s' % type(e).__name__)
            continue
    if saved:
        _scan(saved)
    return saved

def save_success(r):
    uid = (r.get('uid') or '').strip()
    pw = (r.get('pass') or r.get('password') or '').strip()
    if not uid or not pw:
        return False
    p = success_path()
    try:
        if os.path.exists(p):
            with open(p, encoding='utf-8', errors='ignore') as f:
                for l in f:
                    if not l.split('|', 1)[0].strip() == uid:
                        continue
                    return True
    except Exception as e:
        dlog('success save %s' % type(e).__name__)
        return False
    with open(p, 'a', encoding='utf-8') as f:
        f.write(f'{uid!s}|{pw!s}\n')
    _chmod600(p)
    _scan(p)
    return True

if IS_64BIT:
    IMPERSONATE = ['safari17_2_ios', 'safari18_0_ios', 'chrome124', 'chrome120', 'chrome110']
else:
    IMPERSONATE = ['chrome110', 'chrome120', 'safari15_5', 'chrome99']
LITE_UA = 'Mozilla/5.0 (Linux; Android 10; SM-A105F Build/QP1A.190711.020; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/111.0.0.0 Mobile Safari/537.36 [FBAN/FBLITE;FBAV/400.0.0.10.101;FBPN/com.facebook.lite;FBLC/en_US;FBOS/10]'
UA_POOL = [LITE_UA, 'Mozilla/5.0 (Linux; Android 13; SM-A546B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36 [FBAN/FBLITE;FBAV/400.0.0.10.101;FBPN/com.facebook.lite;FBLC/en_US;FBOS/13]', 'Mozilla/5.0 (Linux; Android 12; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/118.0.0.0 Mobile Safari/537.36 [FBAN/FBLITE;FBAV/390.0.0.8.100;FBPN/com.facebook.lite;FBLC/en_US;FBOS/12]', 'Mozilla/5.0 (Linux; Android 11; M2101K6G) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 [FBAN/FBLITE;FBAV/395.0.0.6.101;FBPN/com.facebook.lite;FBLC/en_US;FBOS/11]', 'Mozilla/5.0 (Linux; Android 9; Redmi Note 8 Build/PKQ1.190616.001; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/99.0.4844.88 Mobile Safari/537.36 [FBAN/FBLITE;FBAV/320.0.0.9.100;FBPN/com.facebook.lite;FBLC/en_US;FBOS/9]']
FIRST_M = ['Hasan', 'Siam', 'Rakib', 'Tanvir', 'Nayeem', 'Arif', 'Sabbir', 'Mehedi', 'Rasel', 'Fahim', 'Shakib', 'Noman', 'Rifat', 'Tamim', 'Jahid', 'Sohan', 'Imran', 'Rony', 'Nabil', 'Shanto']
FIRST_F = ['Sadia', 'Nusrat', 'Tasnim', 'Mim', 'Rima', 'Sumaiya', 'Farhana', 'Jannat', 'Ayesha', 'Sanjida', 'Mitu', 'Popy', 'Shorna', 'Laboni', 'Tania', 'Sraboni', 'Nipa', 'Anika', 'Munia', 'Joya']
LAST_N = ['Biswas', 'Islam', 'Hossain', 'Ahmed', 'Rahman', 'Sarker', 'Hasan', 'Chowdhury', 'Mia', 'Sheikh', 'Talukder', 'Molla', 'Howlader', 'Bhuiyan', 'Akter', 'Khatun']
CC_INFO = {'880': (10, '0'), '91': (10, '0'), '92': (10, '0'), '94': (9, '0'), '977': (10, '0'), '1': (10, '1'), '44': (10, '0'), '61': (9, '0'), '62': (10, '0'), '60': (9, '0'), '65': (8, ''), '66': (9, '0'), '84': (9, '0'), '63': (10, '0'), '95': (9, '0'), '855': (9, '0'), '856': (9, '0'), '971': (9, '0'), '966': (9, '0'), '974': (8, ''), '965': (8, ''), '20': (10, '0'), '234': (10, '0'), '254': (9, '0'), '255': (9, '0'), '256': (9, '0'), '27': (9, '0'), '233': (9, '0'), '212': (9, '0'), '213': (9, '0'), '216': (8, ''), '90': (10, '0'), '98': (10, '0'), '7': (10, '8'), '380': (9, '0'), '48': (9, ''), '49': (10, '0'), '33': (9, '0'), '39': (10, ''), '34': (9, ''), '55': (11, '0'), '52': (10, ''), '54': (10, '0'), '57': (10, '0'), '249': (9, '0')}
ERR_WORDS = [('already registered', 'USED'), ('already have an account', 'USED'), ('already been registered', 'USED'), ('already taken', 'USED'), ('too many', 'LIMIT'), ('try again later', 'LIMIT'), ('reached the limit', 'LIMIT'), ('temporarily blocked', 'LIMIT'), ('valid phone', 'BADNUM'), ('valid number', 'BADNUM'), ('valid mobile', 'BADNUM'), ('different number', 'BADNUM'), ('please enter a valid', 'BADNUM'), ("isn't valid", 'BADNUM'), ('invalid number', 'BADNUM'), ('not a valid', 'BADNUM'), ("couldn't create your account", 'FAIL'), ("wasn't created", 'FAIL'), ('please choose a password', 'FAIL')]
CONFIRM_WORDS = ('confirmation code', 'enter the code', 'confirm your phone', 'confirmphone', 'sent you a code', 'confirm your number', 'confirm your mobile', 'code sent', 'enter code')
CHECKPOINT_WORDS = ('checkpoint', 'confirm your identity', 'we need to confirm', 'security check', 'unusual activity', 'help us confirm', 'review your account', 'verify your account', "confirm it's you", 'confirm its you', 'suspicious activity', "we'll need to confirm", 'we will need to confirm', 'enter the code we sent', 'two-factor', 'two factor', 'logged in from a new device', 'approve this login')
SKIP_HINTS = ('skip', 'not now', 'not, now', 'later', 'remind me')
CODE_FIELDS = ('code', 'sms_code', 'pin', 'approvals_code')
DEFAULT_COOKIES = 'datr=grH-ajAa3QHSpdncPvhXTgGu; m_pixel_ratio=2; wd=360x800; ps_l=0; ps_n=0'

def clr():
    if os.name == 'nt':
        os.system('cls')
        return
    None('clear')

def w(t='', end='\n'):
    sys.stdout.write(str(t) + end)
    sys.stdout.flush()

def rule(ch='─', n=None, col=None):
    w((col or GY) + '  ' + ch * (n or WIDTH + 2) + R)

def pause():
    w()
    try:
        input(GY + '  ↩ Enter...' + R)
    except EOFError:
        pass

def dlog(m):
    try:
        with open(DEBUG_LOG, 'a', encoding='utf-8') as f:
            f.write(f'[{time.strftime('%H:%M:%S')!s}] {m!s}\n')
    except Exception:
        return

def _chmod600(p):
    try:
        os.chmod(p, 384)
    except Exception:
        pass

DEFAULTS = {'password': '', 'cc': '880', 'proxy': '', 'delay': 8, 'retries': 6, 'timeout': 35, 'skip_probe': True}

def load_cfg():
    d = dict(DEFAULTS)
    try:
        with open(CONFIG_FILE) as f:
            d.update(json.load(f))
    except Exception:
        pass
    return d

def save_cfg(c):
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(c, f, indent=2)
        _chmod600(CONFIG_FILE)
    except Exception:
        pass

def load_proxies():
    o = []
    try:
        with open(PROXY_FILE) as f:
            for l in f:
                p = l.strip()
                if p and not p.startswith('#'):
                    o.append(p)
    except Exception:
        return o
    try:
        pass
    except Exception:
        pass
    return o

def base_cookies():
    with open(COOKIE_FILE) as f:
        return f.read().strip()

def mask(p):
    if not p:
        return GY + '(not set)' + R
    if len(p) <= 4:
        return '*' * len(p)
    return p[:2] + '*' * (len(p) - 4) + p[-2:]

def norm_number(raw, cc):
    d = re.sub('\\D', '', raw or '')
    if not d:
        return ''
    if d.startswith('00'):
        d = d[2:]
    nat, trunk = CC_INFO.get(cc, (0, '0'))
    if not d.startswith(cc):
        if trunk and d.startswith(trunk):
            d = d[len(trunk):]
        d = cc + d
    if nat and len(d) < len(cc) + nat - 2:
        return ''
    if len(d) > 15:
        return ''
    return d

def variants(num, cc):
    '''E.164 first (+), then bare, then 00, then national trunk form.'''

    d = re.sub('\\D', '', num or '')
    if not d:
        return ['']
    out = ['+' + d, d, '00' + d]
    nat, trunk = CC_INFO.get(cc, (0, '0'))
    if d.startswith(cc) and len(d) > len(cc) + 5:
        out.append((trunk or '') + d[len(cc):])
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res

def jazoest(lsd):
    if lsd:
        return '2' + ''.join((str(ord(c)) for c in lsd))
    return ''

def printer_id():
    return ''.join((random.choice('0123456789abcdef') for _ in range(32)))

LSD_PATTERNS = [re.compile('"LSD",\\[\\],\\{"token":"([^"]+)"\\}'), re.compile('"lsd"\\s*:\\s*"([^"]+)"'), re.compile('name="lsd"\\s+value="([^"]+)"'), re.compile('name="lsd"[^>]*?value="([^"]+)"'), re.compile('\\["LSD",\\[\\],\\{"token":"([^"]+)"\\}'), re.compile('"token"\\s*:\\s*"([^"]+)"')]
DTSG_PATTERNS = [re.compile('"DTSGInitialData",\\[\\],\\{"token":"([^"]+)"\\}'), re.compile('name="fb_dtsg"\\s+value="([^"]+)"'), re.compile('name="fb_dtsg"[^>]*?value="([^"]+)"'), re.compile('"fb_dtsg"\\s*:\\s*"([^"]+)"')]
REV_PATTERN = re.compile('"server_revision"\\s*:\\s*(\\d+)')
HSI_PATTERN = re.compile('"hsi"\\s*:\\s*"(\\d+)"')
HS_PATTERN = re.compile('"haste_session"\\s*:\\s*"([^"]+)"')
DYN_PATTERN = re.compile('"__dyn"\\s*:\\s*"([^"]+)"')
DEFAULT_REV = '1054618140'
DEFAULT_HSI = '7707864257778152385'
DEFAULT_HS = '20771.HYP:frl_comet_auth_pkg.2.1...0'
DEFAULT_DYN = '7xeUmwlE6XwkEiB4K7oFomgwTxB35oz8h2pxi4Eywdo5u4o1mxy7m1uxuCFQ84K'
TP = ['name="%s"[^>]*?value="([^"]+)"', 'value="([^"]+)"[^>]*?name="%s"', '"%s"\\s*:\\s*"([^"]+)"']
TOK_RE = re.compile('e_token=([A-Za-z0-9_\\-]{6,})')

def tok(h, n):
    for p in TP:
        m = re.search(p % n, h)
        if not m:
            continue
        return m.group(1)
    return ''

def _first(patterns, blob, default=''):
    for p in patterns:
        m = p.search(blob)
        if m:
            return m.group(1)
    return default

def extract_tokens(html, cookies=None, xref='', url=''):
    '''Never returns an empty dict: fills fallbacks for every field.'''

    blob = '\n'.join([html or '', unquote(url or ''), unquote(xref or '')])
    jar = cookies or {}
    lsd = _first(LSD_PATTERNS, blob)
    if not lsd:
        lsd = jar.get('lsd', '') or jar.get('_lsd', '')
    fb_dtsg = _first(DTSG_PATTERNS, blob) or jar.get('fb_dtsg', '')
    t = {'lsd': lsd, 'fb_dtsg': fb_dtsg, 'rev': _first([REV_PATTERN], blob, DEFAULT_REV), 'hsi': _first([HSI_PATTERN], blob, DEFAULT_HSI), 'hs': _first([HS_PATTERN], blob, DEFAULT_HS), 'dyn': _first([DYN_PATTERN], blob, DEFAULT_DYN)}
    if lsd:
        t['jazoest'] = jazoest(lsd)
        return t
    if fb_dtsg:
        t['jazoest'] = jazoest(fb_dtsg)
        return t
    joined = ''.join((str(v) for v in jar.values()))
    t['jazoest'] = jazoest(joined) if joined else ''
    return t

def read_form(html):
    blks = re.findall('<form[^>]*>.*?</form>', html or '', re.S | re.I)
    if blks:
        blks.sort(key=(lambda b: ('reg_email__' not in b, -len(b))))
        blk = blks[0]
    else:
        blk = html or ''
    m = re.search('action="([^"]+)"', blk, re.I)
    action = (m.group(1) if m else '').replace('&amp;', '&')
    inputs, selects = {}, {}
    for t in re.findall('<input[^>]*>', blk, re.I):
        n = re.search('name="([^"]+)"', t)
        if n:
            ty = re.search('type="([^"]+)"', t)
            vv = re.search('value="([^"]*)"', t)
            inputs[n.group(1)] = ty.group(1).lower() if ty else 'text', vv.group(1) if vv else ''
    for sm in re.findall('<select[^>]*>.*?</select>', blk, re.S | re.I):
        n = re.search('name="([^"]+)"', sm)
        if n:
            opts = []
            for om in re.findall('<option[^>]*>(.*?)</option>', sm, re.S | re.I):
                val = re.search('value="([^"]*)"', om)
                txt = re.sub('<[^>]+>', '', om).strip()
                opts.append((val.group(1) if val else txt, txt))
            selects[n.group(1)] = opts
    return action, inputs, selects

def plain_text(html, limit=400):
    try:
        t = re.sub('<script[^>]*>.*?</script>', ' ', html or '', flags=re.S | re.I)
        t = re.sub('<style[^>]*>.*?</style>', ' ', t, flags=re.S | re.I)
        t = re.sub('<[^>]+>', ' ', t)
        t = re.sub('\\s+', ' ', t).strip()
        return t[:limit]
    except Exception:
        return ''

def has_any(low, words):
    return any((x in low for x in words))

HAVE_CFFI = False
try:
    from curl_cffi import requests as cffi_requests
    HAVE_CFFI = True
except Exception:
    pass
import requests as plain_requests

def _imp_targets():
    '''Filter impersonate list to what this build actually supports.'''

    if not HAVE_CFFI:
        return []
    try:
        from curl_cffi.requests import BrowserType
    except Exception:
        return list(IMPERSONATE)
    try:
        supported = {b.value for b in BrowserType}
    except Exception:
        return list(IMPERSONATE)
    good = [t for t in IMPERSONATE if t in supported]
    return good or ['chrome110']

def _mk_cookie(name, value, domain='.facebook.com', path='/'):
    try:
        from requests.cookies import create_cookie
        return create_cookie(name, value, domain=domain, path=path)
    except Exception:
        from http.cookiejar import Cookie
        return Cookie(0, name, value, None, False, domain, True, domain.startswith('.'), path, True, False, None, True, None, None, {})

def set_ck(s, name, value):
    for fn in (lambda: s.cookies.set(name, value, domain='.facebook.com', path='/')), (lambda: s.cookies.set_cookie(_mk_cookie(name, value))), (lambda: s.cookies.__setitem__(name, value)):
        try:
            fn()
        except Exception:
            continue
        return True
    return False

def seed(s):
    for part in base_cookies().replace('\n', ';').split(';'):
        if '=' not in part:
            continue
        k, v = part.split('=', 1)
        k, v = k.strip(), v.strip()
        if k:
            set_ck(s, k, v)

def new_session(cfg, proxy=None, ua=None):
    s = None
    targets = _imp_targets()
    if targets:
        for imp in random.sample(targets, len(targets)):
            try:
                s = cffi_requests.Session(impersonate=imp)
                break
            except Exception:
                continue
    if s is None:
        s = plain_requests.Session()
    try:
        s.trust_env = False
    except Exception:
        pass
    s.headers.update({'User-Agent': ua or random.choice(UA_POOL), 'Accept-Language': 'en-US,en;q=0.9', 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'X-Requested-With': 'com.facebook.lite', 'Cache-Control': 'max-age=0', 'sec-fetch-site': 'none', 'sec-fetch-mode': 'navigate', 'sec-fetch-dest': 'document', 'upgrade-insecure-requests': '1'})
    px = proxy or (cfg.get('proxy') or '').strip()
    if px:
        s.proxies = {'http': px, 'https': px}
    seed(s)
    return s

def ck(s):
    for fn in (lambda: dict(s.cookies.get_dict())), (lambda: {c.name: c.value for c in s.cookies.jar}), (lambda: dict(s.cookies)):
        try:
            pass
        except Exception:
            continue
        return fn()
    return {}

def set_xref(s, qs, path='/mreg'):
    r = path + qs
    val = quote(json.dumps({'r': r, 'h': r, 's': 'm'}, separators=(',', ':')), safe='')
    set_ck(s, 'x-referer', val)

SPIN = list('⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏')

class Spin:
    def __init__(self, l):
        self.l, self.on = l, False

    def _r(self):
        i = 0
        while self.on:
            w('\r  ' + CY + SPIN[i % 10] + R + GY + ' ' + self.l + R, end='')
            i += 1
            time.sleep(0.08)
        w('\r' + ' ' * (WIDTH + 6) + '\r', end='')

    def start(self):
        if NOCOLOR:
            w('  · ' + self.l + '...')
            return
        self.on = True
        threading.Thread(target=self._r, daemon=True).start()

    def stop(self):
        self.on = False
        time.sleep(0.1)


def from_xref(s):
    try:
        raw = ck(s).get('x-referer', '')
        if not raw:
            return ('', '', '')
        dec = unquote(raw)
        e = re.search('e_token=([A-Za-z0-9_\\-]+)', dec)
        d = re.search('d_hash=([A-Fa-f0-9]+)', dec)
        c = re.search('cid=(\\d+)', dec)
        return e.group(1) if e else '', d.group(1) if d else '', c.group(1) if c else ''
    except Exception:
        return ('', '', '')

HOSTS = (('https://m.facebook.com/reg/', 'https://m.facebook.com/'), ('https://mbasic.facebook.com/reg/', 'https://mbasic.facebook.com/'), ('https://m.facebook.com/reg/?cid=103&refid=8', 'https://m.facebook.com/'), ('https://free.facebook.com/reg/', 'https://free.facebook.com/'), ('https://m.facebook.com/login/', 'https://m.facebook.com/'), ('https://mbasic.facebook.com/login/', 'https://mbasic.facebook.com/'))

def _grab_tokens(html, url, xref):
    blob = (html or '') + '\n' + unquote(url or '') + '\n' + unquote(xref or '')
    e = d = c = ''
    m = TOK_RE.search(blob)
    if m:
        e = m.group(1)
    m = re.search('d_hash=([A-Fa-f0-9]{6,})', blob)
    if m:
        d = m.group(1)
    m = re.search('cid=(\\d{1,6})', blob)
    if m:
        c = m.group(1)
    return e, d, c

def solve_challenge(s, html, cfg):
    """Meta's /__rd_verify_ interstitial — one POST clears it."""

    m = re.search("fetch\\('(/__rd_verify_[^']+)'\\s*,", html or '')
    if not m:
        return False
    try:
        s.post('https://m.facebook.com' + m.group(1), timeout=cfg['timeout'], headers={'Accept': '*/*', 'Referer': 'https://m.facebook.com/', 'X-Requested-With': 'com.facebook.lite', 'sec-fetch-site': 'same-origin', 'sec-fetch-mode': 'cors', 'sec-fetch-dest': 'empty'})
        return True
    except Exception:
        return False

def _get(s, url, cfg, ref=None, trace=None):
    try:
        r = s.get(url, timeout=cfg['timeout'], allow_redirects=True, headers={'Referer': ref} if ref else None)
    except Exception as e:
        if trace is not None:
            trace.append(f'get {url.split('//')[-1][:16]!s} {type(e).__name__!s}')
        return
    if not r.status_code == 403:
        if '__rd_verify_' in (r.text or ''):
            pass
    if solve_challenge(s, r.text, cfg):
        try:
            r = s.get(url, timeout=cfg['timeout'], allow_redirects=True, headers={'Referer': ref} if ref else None)
        except Exception:
            pass
        return r
    return r

def harvest(s, trace, cfg):
    '''Token optional — never aborts. Form action and constructed submit
    endpoints are the fallback, so a missing token only degrades quality.'''

    _get(s, 'https://m.facebook.com/', cfg, trace=trace)
    best = None
    for url, ref in HOSTS:
        host = url.split('//')[1].split('/')[0]
        r = _get(s, url, cfg, ref=ref, trace=trace)
        if r is None:
            continue
        trace.append('reg %s/%dB' % (r.status_code, len(r.text or '')))
        if r.status_code != 200:
            continue
        html = r.text or ''
        act, inputs, selects = read_form(html)
        jar = ck(s)
        t = extract_tokens(html, jar, jar.get('x-referer', ''), r.url)
        lsd = t['lsd'] or inputs.get('lsd', ('', ''))[1] or tok(html, 'lsd')
        e2, d2, c2 = from_xref(s)
        etok = inputs.get('e_token', ('', ''))[1] or tok(html, 'e_token') or e2
        dhash = inputs.get('d_hash', ('', ''))[1] or tok(html, 'd_hash') or d2
        cid = inputs.get('cid', ('', ''))[1] or c2
        e3, d3, c3 = _grab_tokens(html, r.url, jar.get('x-referer', ''))
        etok, dhash, cid = etok or e3, dhash or d3, cid or c3
        if not etok and act:
            m = TOK_RE.search(act)
            if m:
                etok = m.group(1)
        if not lsd:
            trace.append('no lsd @%s (fallback)' % host)
        if 'reg_email__' not in html:
            trace.append('no reg field @%s' % host)
        base = 'https://' + host
        q = []
        if etok:
            q.append('e_token=' + etok)
        if dhash:
            q.append('d_hash=' + dhash)
        if cid:
            q.append('cid=' + cid)
        q += ['app_version=310', 'tg=201', 'cct=0', 'src=0', 'soft=hjk']
        qs = '?' + '&'.join(q)
        acts = []
        if act:
            acts.append(act if act.startswith('http') else base + act)
        acts += [base + '/reg/submit/' + qs, base + '/mreg/submit/' + qs, base + '/reg/']
        seen = []
        for a in acts:
            if a not in seen:
                seen.append(a)
        trace.append('tok e=%s d=%s l=%s f=%d' % ('y' if etok else 'n', 'y' if dhash else 'n', 'y' if lsd else 'n', len(inputs)))
        cand = {'inputs': inputs, 'selects': selects, 'actions': seen, 'base': base, 'lsd': lsd, 'jazoest': t['jazoest'], 'fb_dtsg': t['fb_dtsg'], 'rev': t['rev'], 'hsi': t['hsi'], 'hs': t['hs'], 'dyn': t['dyn'], 'etok': etok, 'dhash': dhash, 'cid': cid, 'src': url, 'qs': qs}
        if 'reg_email__' in html and lsd:
            return cand
        if best is None or lsd and not best['lsd']:
            best = cand
        if not 'reg_email__' in html:
            continue
        if best is not None:
            continue
        best = cand
        continue
    if best:
        return best
    trace.append('synthesised fallback token set')
    base = 'https://m.facebook.com'
    qs = '?app_version=310&tg=201&cct=0&src=0&soft=hjk'
    return {'inputs': {}, 'selects': {}, 'base': base, 'lsd': '', 'jazoest': '', 'fb_dtsg': '', 'rev': DEFAULT_REV, 'hsi': DEFAULT_HSI, 'hs': DEFAULT_HS, 'dyn': DEFAULT_DYN, 'etok': '', 'dhash': '', 'cid': '', 'src': base + '/reg/', 'qs': qs, 'actions': [base + '/reg/submit/' + qs, base + '/mreg/submit/' + qs, base + '/reg/']}

def build_payload(tk, p, phone, cc):
    data = {}
    for name, (typ, val) in tk['inputs'].items():
        if typ == 'hidden' or name.lower() in ('lsd', 'jazoest'):
            data[name] = val
    for name, opts in tk['selects'].items():
        n = name.lower()
        if 'month' in n:
            want = str(p['bm'])
        elif 'day' in n:
            want = str(p['bd'])
        elif 'year' in n:
            want = str(p['by'])
        elif 'country' in n:
            want = cc
        elif 'sex' in n or 'gender' in n:
            want = p['sex']
        for v, t in opts:
            if v == want or t.strip().startswith(want):
                data[name] = v
            break
    lsd = tk['lsd'] or tok('', 'lsd')
    data.update({'firstname': p['first'], 'lastname': p['last'], 'reg_email__': phone, 'reg_email_confirmation__': phone, 'reg_passwd__': p['password'], 'sex': p['sex'], 'birthday_month': str(p['bm']), 'birthday_day': str(p['bd']), 'birthday_year': str(p['by']), 'did_use_phone': '1', '__CONFIRM__': '1', 'terms': 'on', 'submit': 'Sign Up', 'lsd': lsd, 'jazoest': tk.get('jazoest') or jazoest(lsd), 'app_version': '310', 'tg': '201', 'cct': '0', 'src': '0', 'soft': 'hjk', '__rev': tk.get('rev') or DEFAULT_REV, '__hsi': tk.get('hsi') or DEFAULT_HSI, '__dyn': tk.get('dyn') or DEFAULT_DYN})
    if tk.get('fb_dtsg'):
        data['fb_dtsg'] = tk['fb_dtsg']
    if tk['etok']:
        data['e_token'] = tk['etok']
    if tk['dhash']:
        data['d_hash'] = tk['dhash']
    if tk['cid']:
        data['cid'] = tk['cid']
    for k in list(data):
        if 'country' in k.lower():
            data[k] = cc
    data.pop('password', None)
    return data

def looks_done(s, text):
    if ck(s).get('c_user'):
        return True
    low = (text or '').lower()
    if has_any(low, CONFIRM_WORDS):
        return True
    if has_any(low, CHECKPOINT_WORDS):
        return True
    return any((p in low for p, _ in ERR_WORDS))

def verify_session(s):
    """Sweep for a live c_user / profile id. Returns uid or ''."""

    c = ck(s)
    if c.get('c_user'):
        return c['c_user']
    for url in ('https://m.facebook.com/home.php', 'https://m.facebook.com/profile.php', 'https://mbasic.facebook.com/profile.php'):
        try:
            r = s.get(url, timeout=20, allow_redirects=True)
        except Exception:
            continue
        c = ck(s)
        if c.get('c_user'):
            return c['c_user']
        m = re.search('[?&]id=(\\d{6,})', r.url or '')
        if m:
            return m.group(1)
        m = re.search('name="c_user"\\s+content="(\\d+)"', r.text or '')
        if not m:
            continue
        return m.group(1)
    return ''

def try_skip(s, html, base, cfg):
    for m in re.finditer('<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html or '', re.S | re.I):
        url = m.group(1).replace('&amp;', '&')
        txt = re.sub('<[^>]+>', ' ', m.group(2)).strip().lower()
        if not any((h in txt for h in SKIP_HINTS)):
            continue
        u = url if url.startswith('http') else base + url
        try:
            r = s.get(u, timeout=cfg['timeout'], allow_redirects=True)
        except Exception:
            continue
        if not verify_session(s):
            continue
        return True, r
    for m in re.finditer('<form[^>]*>.*?</form>', html or '', re.S | re.I):
        if re.search('name="(skip|not_now|action)"', m.group(0), re.I):
            act, inputs, _ = read_form(m.group(0))
            if not act:
                continue
            u = act if act.startswith('http') else base + act
            data = {k: v[1] for k, v in inputs.items()}
            data.setdefault('skip', '1')
            try:
                r = s.post(u, data=data, timeout=cfg['timeout'], allow_redirects=True)
            except Exception:
                continue
            if not verify_session(s):
                continue
        return True, r
    return (False, None)

def login_uid(phone, pw, cfg, cookies):
    s = new_session(cfg)
    for k, v in (cookies or {}).items():
        set_ck(s, k, v)
    try:
        r = s.get('https://m.facebook.com/login/', timeout=cfg['timeout'], allow_redirects=True)
    except Exception as e:
        dlog('login get %s' % type(e).__name__)
        return '', {}
    html = r.text or ''
    lsd = tok(html, 'lsd') or extract_tokens(html, ck(s))['lsd']
    act, inputs, _ = read_form(html)
    data = {'email': phone, 'pass': pw, 'login': 'Log In'}
    if lsd:
        data.update({'lsd': lsd, 'jazoest': jazoest(lsd)})
    for k, (t, v) in inputs.items():
        if t == 'hidden':
            data.setdefault(k, v)
    if not act:
        act = '/login/device-based/regular/login/'
    url = act if act.startswith('http') else 'https://m.facebook.com' + act
    try:
        s.post(url, data=data, timeout=cfg['timeout'], allow_redirects=True, headers={'Referer': 'https://m.facebook.com/login/', 'Origin': 'https://m.facebook.com', 'Content-Type': 'application/x-www-form-urlencoded', 'x-fb-lsd': lsd, 'sec-fetch-site': 'same-origin', 'sec-fetch-mode': 'cors', 'sec-fetch-dest': 'empty'})
    except Exception as e:
        dlog('login post %s' % type(e).__name__)
    c = ck(s)
    if c.get('c_user'):
        return c['c_user'], c
    uid = verify_session(s)
    if uid:
        return uid, ck(s)
    return '', c

def one_attempt(p, cfg, trace, fmt, proxy, ua=None):
    s = new_session(cfg, proxy, ua)
    tk = harvest(s, trace, cfg)
    if not tk:
        raise RuntimeError('harvest failed | ' + ' , '.join(trace[-3:]))
    phone = re.sub('\\D', '', fmt)
    data = build_payload(tk, p, phone, cfg['cc'])
    set_xref(s, tk['qs'])
    post_h = {'Referer': tk['base'] + '/reg/' + tk['qs'], 'Origin': tk['base'], 'Content-Type': 'application/x-www-form-urlencoded', 'sec-fetch-site': 'same-origin', 'sec-fetch-mode': 'cors', 'sec-fetch-dest': 'empty'}
    if tk['lsd']:
        post_h['x-fb-lsd'] = tk['lsd']
    pr, best = None, None
    for act in tk['actions']:
        try:
            time.sleep(random.uniform(0.5, 1.4))
            pr = s.post(act, data=data, timeout=cfg['timeout'] + 10, allow_redirects=True, headers=post_h)
            trace.append('post %s -> %s/%dB' % (act.split('facebook.com')[-1][:20], pr.status_code, len(pr.text or '')))
            if pr.status_code < 400:
                if len(pr.text or '') > 800:
                    best = pr
                    if looks_done(s, pr.text):
                        break
        except Exception as e:
            trace.append('post err %s' % type(e).__name__)
    pr = best or pr
    if pr is None:
        raise RuntimeError('all submit paths failed')
    body = pr.text or ''
    low = body.lower()
    final_url = (pr.url or '').lower()
    uid = verify_session(s)
    if uid:
        return {'status': 'OK', 'uid': uid, 'cookies': ck(s), 'fmt': fmt, 'confirmed': True}
    a2, f2, _ = read_form(body)
    has_code_field = bool(a2) and any((k in f2 for k in CODE_FIELDS))
    is_confirm = has_any(low, CONFIRM_WORDS) or has_code_field or a2 and 'confirm' in a2.lower()
    is_checkpoint = has_any(low, CHECKPOINT_WORDS) or 'checkpoint' in final_url
    if is_confirm and cfg.get('skip_probe', True):
        ok, _ = try_skip(s, body, tk['base'], cfg)
        if ok:
            uid = verify_session(s)
            return {'status': 'OK', 'uid': uid, 'cookies': ck(s), 'fmt': fmt, 'confirmed': True}
    uid, lc = login_uid(phone, p['password'], cfg, ck(s))
    if uid:
        return {'status': 'OK', 'uid': uid, 'cookies': lc or ck(s), 'fmt': fmt, 'confirmed': not is_confirm}
    if is_checkpoint:
        uid = verify_session(s)
        if uid:
            return {'status': 'OK', 'uid': uid, 'cookies': ck(s), 'fmt': fmt, 'confirmed': False}
        a3, f3, _ = read_form(body)
        if a3:
            if any((k in f3 for k in CODE_FIELDS)):
                return {'status': 'CONFIRM', 'uid': '', 'cookies': ck(s), 'action': a3, 'fields': {k: v[1] for k, v in f3.items()}, 'confirm_url': pr.url, 'fmt': fmt, 'confirmed': False, 'err': 'checkpoint - needs code'}
        return {'status': 'CHECKPOINT', 'uid': '', 'cookies': ck(s), 'err': 'checkpoint on submit', 'fmt': fmt, 'confirm_url': pr.url}
    if is_confirm:
        return {'status': 'CONFIRM', 'uid': '', 'cookies': ck(s), 'action': a2, 'fields': {k: v[1] for k, v in f2.items()}, 'confirm_url': pr.url, 'fmt': fmt, 'confirmed': False}
    for phrase, st in ERR_WORDS:
        if not phrase in low:
            continue
        return {'status': st, 'uid': '', 'cookies': ck(s), 'err': phrase, 'fmt': fmt}
    if 'reg_email__' in body:
        raw = re.findall('class="[^"]*(?:error|_5s6c|mfsm)[^"]*"[^>]*>(.*?)<', body, re.S)
        msg = ' | '.join((re.sub('<[^>]+>', ' ', x).strip() for x in raw))[:140]
        return {'status': 'FAIL', 'uid': '', 'cookies': ck(s), 'err': 're-render: ' + (msg or 'no msg'), 'fmt': fmt}
    snippet = plain_text(body, 120)
    try:
        with open(DEBUG_HTML, 'w', encoding='utf-8', errors='replace') as f:
            f.write(body)
    except Exception:
        pass
    return {'status': 'FAIL', 'uid': '', 'cookies': ck(s), 'err': f'unknown {pr.status_code!s} | {snippet or 'empty body'!s}', 'fmt': fmt, 'retry': True}

def create_account(phone, pw, cfg, proxies):
    if random.random() < 0.5:
        first, sex = random.choice(FIRST_F), '1'
    else:
        first, sex = random.choice(FIRST_M), '2'
    p = {'phone': phone, 'password': pw, 'first': first, 'last': random.choice(LAST_N), 'sex': sex, 'by': random.randint(1992, 2005), 'bm': random.randint(1, 12), 'bd': random.randint(1, 28)}
    name = f'{first!s} {p['last']!s}'
    fmts = variants(phone, cfg['cc'])
    pool = list(proxies)
    random.shuffle(pool)
    trace, err = [], ''
    tries = max(2, int(cfg.get('retries', 6)))
    last = None
    for i in range(tries):
        fmt = fmts[min(i // 2, len(fmts) - 1)]
        px = pool[i % len(pool)] if pool else None
        ua = UA_POOL[i % len(UA_POOL)]
        try:
            r = one_attempt(p, cfg, trace, fmt, px, ua)
            r.update({'name': name, 'pass': pw, 'phone': phone})
            if r['status'] == 'OK':
                if not r.get('uid'):
                    r['uid'] = resolve_uid(r.get('cookies', {}), cfg)
                return r
        except Exception as e:
            err = f'{type(e).__name__!s}: {str(e)[:60]!s}'
            dlog('try %d %s -> %s' % (i + 1, phone, err))
            time.sleep(random.uniform(1.0, 2.2))
        try:
            if r['status'] in ('USED', 'LIMIT', 'CONFIRM'):
                return r
        except Exception as e:
            err = f'{type(e).__name__!s}: {str(e)[:60]!s}'
            dlog('try %d %s -> %s' % (i + 1, phone, err))
            time.sleep(random.uniform(1.0, 2.2))
        try:
            if r['status'] == 'CHECKPOINT':
                last = r
                if i + 1 < tries:
                    err = 'checkpoint, retrying'
                    time.sleep(random.uniform(1.0, 2.2))
                    continue
                return r
        except Exception as e:
            err = f'{type(e).__name__!s}: {str(e)[:60]!s}'
            dlog('try %d %s -> %s' % (i + 1, phone, err))
            time.sleep(random.uniform(1.0, 2.2))
        try:
            if r['status'] == 'BADNUM':
                err = 'invalid format (%s)' % fmt
                continue
        except Exception as e:
            err = f'{type(e).__name__!s}: {str(e)[:60]!s}'
            dlog('try %d %s -> %s' % (i + 1, phone, err))
            time.sleep(random.uniform(1.0, 2.2))
        try:
            if r.get('retry'):
                last = r
                err = str(r.get('err'))[:80]
                time.sleep(random.uniform(1.0, 2.2))
                continue
        except Exception as e:
            err = f'{type(e).__name__!s}: {str(e)[:60]!s}'
            dlog('try %d %s -> %s' % (i + 1, phone, err))
            time.sleep(random.uniform(1.0, 2.2))
        try:
            pass
        except Exception as e:
            err = f'{type(e).__name__!s}: {str(e)[:60]!s}'
            dlog('try %d %s -> %s' % (i + 1, phone, err))
            time.sleep(random.uniform(1.0, 2.2))
        return r
    if last:
        last.update({'name': name, 'pass': pw, 'phone': phone})
        return last
    return {'status': 'FAIL', 'name': name, 'pass': pw, 'phone': phone, 'uid': '', 'cookies': {}, 'err': err or 'unknown'}

def resolve_uid(c, cfg):
    if (c or {}).get('c_user'):
        return c['c_user']
    s = new_session(cfg)
    for k, v in (c or {}).items():
        set_ck(s, k, v)
    return verify_session(s)

def do_confirm(item, code, cfg):
    s = new_session(cfg)
    for k, v in (item.get('cookies') or {}).items():
        set_ck(s, k, v)
    act, flds = item.get('action') or '', dict(item.get('fields') or {})
    if not act:
        try:
            r = s.get(item.get('confirm_url') or 'https://m.facebook.com/confirmphone.php', timeout=cfg['timeout'], allow_redirects=True)
        except Exception as e:
            return {'status': 'FAIL', 'err': type(e).__name__}
        act, f2, _ = read_form(r.text or '')
        flds = {k: v[1] for k, v in f2.items()}
    if not act:
        return {'status': 'FAIL', 'err': 'no confirm form'}
    m = re.match('(https?://[^/]+)', act)
    base = m.group(1) if m else 'https://m.facebook.com'
    if act.startswith('/'):
        act = base + act
    fld = next((k for k in CODE_FIELDS if k in flds), 'code')
    flds[fld] = code
    try:
        r = s.post(act, data=flds, timeout=cfg['timeout'] + 5, allow_redirects=True, headers={'Referer': item.get('confirm_url') or act, 'Origin': base, 'Content-Type': 'application/x-www-form-urlencoded'})
    except Exception as e:
        return {'status': 'FAIL', 'err': type(e).__name__}
    low = (r.text or '').lower()
    uid = verify_session(s)
    if uid:
        return {'status': 'OK', 'uid': uid, 'cookies': ck(s)}
    if 'incorrect' in low or 'wrong' in low:
        return {'status': 'WRONG'}
    a2, f2, _ = read_form(r.text or '')
    if a2:
        if any((k in f2 for k in CODE_FIELDS)) or 'confirm' in a2.lower():
            item['action'] = a2
            item['fields'] = {k: v[1] for k, v in f2.items()}
            item['cookies'] = ck(s)
            item['confirm_url'] = r.url
            return {'status': 'RETRY'}
    if has_any(low, CHECKPOINT_WORDS):
        item['cookies'] = ck(s)
        item['confirm_url'] = r.url
        return {'status': 'RETRY'}
    return {'status': 'FAIL', 'err': 'confirm rejected'}

def load_pending():
    try:
        with open(PENDING) as f:
            return json.load(f)
    except Exception:
        return []

def save_pending(x):
    try:
        with open(PENDING, 'w') as f:
            json.dump(x, f, indent=1)
    except Exception:
        return

def push_pending(i):
    x = load_pending()
    if any((p.get('phone') == i.get('phone') for p in x)):
        return
    x.append(i)
    save_pending(x)

def mark_done(num):
    try:
        with open(DONE_FILE, 'a') as f:
            f.write(num + '\n')
    except Exception:
        return

def load_done():
    try:
        with open(DONE_FILE) as f:
            pass
    except Exception:
        return set()
    try:
        return
    except Exception:
        return set()

def store(r, pid, st, cstr):
    try:
        with open(ACCOUNTS, 'a', encoding='utf-8') as f:
            f.write('\n===== %s =====\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
            f.write(f'NAME    : {r['name']!s}\nNUMBER  : +{r['phone']!s}\nPASSWORD: {r['pass']!s}\nUID     : {r.get('uid', '')!s}\nSTATUS  : {st!s}\nPRINTER : {pid!s}\nCOOKIE  : {cstr!s}\n')
        _chmod600(ACCOUNTS)
    except Exception:
        pass
    try:
        with open(ACCOUNTS_J, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'ts': int(time.time()), 'name': r['name'], 'number': r['phone'], 'password': r['pass'], 'uid': r.get('uid', ''), 'status': st, 'confirmed': bool(r.get('confirmed')), 'printer': pid, 'cookies': r.get('cookies', {}), 'err': r.get('err', '')}, ensure_ascii=False) + '\n')
        _chmod600(ACCOUNTS_J)
    except Exception:
        pass

def btop():
    w(GY + ' ┌' + '─' * WIDTH + '┐' + R)

def bsep():
    w(GY + ' ├' + '─' * WIDTH + '┤' + R)

def bbot():
    w(GY + ' └' + '─' * WIDTH + '┘' + R)

def bhead(idx, tag, col):
    left = ' #%-3d' % idx
    pad = max(1, WIDTH - len(left) - len(tag))
    w(GY + ' │' + R + B + WH + left + R + ' ' * pad + col + tag + R + GY + '│' + R)

def bline(label, val, col=WH):
    plain = ' %-10s ▸ ' % label
    room = WIDTH - len(plain) - 1
    v = str(val)
    if len(v) > room:
        v = v[:room - 3] + '...'
    pad = WIDTH - len(plain) - len(v)
    w(GY + ' │' + R + GOLD + plain + R + col + v + R + ' ' * max(0, pad) + GY + '│' + R)

TAGS = {'OK': ('[ READY ]', OKGOLD), 'CONFIRM': ('[ NEEDS CODE ]', BRIGHT), 'CHECKPOINT': ('[ CHECKPOINT ]', AMBER), 'USED': ('[ USED ]', BRONZE), 'LIMIT': ('[ LIMIT ]', AMBER), 'BADNUM': ('[ BADNUM ]', BURNT), 'FAIL': ('[ FAIL ]', BURNT)}

def acc_box(idx, r):
    pid = printer_id()
    c = r.get('cookies', {})
    cstr = '; '.join((f'{k!s}={v!s}' for k, v in c.items())) or '-'
    st = r['status']
    tag, col = TAGS.get(st, TAGS['FAIL'])
    btop()
    bhead(idx, tag, col)
    bsep()
    bline('NAME', r['name'], WH)
    bline('NUMBER', '+' + r['phone'], OKGOLD)
    bline('PASSWORD', r['pass'], BRIGHT)
    bline('UID', r.get('uid') or '-', OKGOLD if r.get('uid') else GY)
    bline('SESSION', 'live' if r.get('confirmed') else 'pending' if st in ('CONFIRM', 'CHECKPOINT') else '-', GY)
    bline('PRINTER ID', pid, GY)
    bline('COOKIE', cstr, DIM)
    bline('FMT', r.get('fmt') or '-', GY)
    bbot()
    if r.get('err'):
        for ln in textwrap.wrap('↳ ' + str(r['err']), WIDTH - 4)[:3]:
            w('  ' + BURNT + ln + R)
    if st in ('OK', 'CONFIRM', 'CHECKPOINT'):
        store(r, pid, st, cstr)
    if st == 'OK':
        p = autosave(r)
        if p:
            w('  ' + OKGOLD + '-> saved: ' + R + DIM + p + R)
        if save_success(r):
            w('  ' + OKGOLD + '-> success log: ' + R + DIM + success_path() + R)

BANNER = [' ███████╗██╗██╗   ██╗ █████╗ ███╗   ███╗', ' ██╔════╝██║╚██╗ ██╔╝██╔══██╗████╗ ████║', ' ███████╗██║ ╚████╔╝ ███████║██╔████╔██║', ' ╚════██║██║  ╚██╔╝  ██╔══██║██║╚██╔╝██║', ' ███████║██║   ██║   ██║  ██║██║ ╚═╝ ██║', ' ╚══════╝╚═╝   ╚═╝   ╚═╝  ╚═╝╚═╝     ╚═╝']

def banner():
    global WIDTH
    WIDTH = _tw()
    clr()
    for ln, c in zip(BANNER, [BRIGHT, BRIGHT, GOLD, AMBER, BRONZE, BRONZE]):
        w(B + c + ln + R)
    w()
    w(B + AMBER + '      T  O  O  L' + R + GY + '  |  FB Auto Creator' + R)
    rule('━', WIDTH + 2, GOLD)
    eng = 'lite mreg' + (' + cffi' if HAVE_CFFI else ' + requests')
    arch = 'x64' if IS_64BIT else 'x86'
    w(GY + '  engine: ' + R + BRIGHT + eng + R + GY + ' · ' + R + OKGOLD + 'v9.4' + R + GY + ' · ' + R + BRONZE + arch + R + GY + ('  [termux]' if IS_TERMUX else '') + R)
    rule('━', WIDTH + 2, GOLD)
    w()

def menu(cfg):
    banner()
    pend = len(load_pending())
    items = [('1', OKGOLD, 'Start creator (no OTP)', True), ('2', BRIGHT, 'Confirm queue (%d)' % pend, True), ('3', GOLD, 'Change password', False), ('4', GOLD, 'View password', False), ('5', GOLD, 'Settings', False), ('6', GOLD, 'Load numbers from file', False), ('7', GOLD, 'Diagnose', False), ('8', GOLD, 'Export accounts (csv)', False), ('9', GOLD, 'Export login sheet', False), ('s', GOLD, 'Show save file path', False), ('d', GOLD, 'Deps / Termux check', False), ('0', BURNT, 'Exit', False)]
    btop()
    w(GY + ' │' + R + B + GOLD + ' MAIN MENU' + R + ' ' * (WIDTH - 10) + GY + '│' + R)
    bsep()
    for k, col, label, _ in items:
        line = f' [{k!s}]  {label!s}'
        w(GY + ' │' + R + col + line + R + ' ' * max(1, WIDTH - len(line)) + GY + '│' + R)
        if not k == '1':
            continue
        line = '      pass: ' + mask(cfg['password'])
        w(GY + ' │' + R + line + R + ' ' * max(1, WIDTH - len(line) + 8) + GY + '│' + R)
        continue
    bbot()
    w()
    try:
        return input(AMBER + '  ❯ Choose : ' + R).strip().lower()
    except EOFError:
        return '0'

def change_password(cfg):
    banner()
    w(B + GOLD + '  NEW PASSWORD' + R)
    rule()
    while True:
        a = input(GY + '  Password : ' + R).strip()
        if len(a) < 6:
            w(BURNT + '  min 6 chars.' + R)
        else:
            if a.lower() in ('123456', 'password', '111111'):
                w(AMBER + '  weak but ok.' + R)
            b = input(GY + '  Confirm  : ' + R).strip()
            if a == b:
                break
            w(BURNT + '  mismatch.' + R)
    cfg['password'] = a
    save_cfg(cfg)
    w()
    w(OKGOLD + '  saved → ' + R + BRIGHT + mask(a) + R)
    pause()

def view_password(cfg):
    banner()
    w(B + GOLD + '  SAVED PASSWORD' + R)
    rule()
    w('  ' + BRIGHT + (cfg['password'] or '(empty)') + R)
    pause()

def show_save_path():
    banner()
    w(B + GOLD + '  SAVE FILE' + R)
    rule()
    p = storage_file()
    w(GY + '  path : ' + R + WH + p + R)
    w(GY + '  format: ' + R + BRIGHT + '+number|uid|password' + R)
    if os.path.exists(p):
        try:
            with open(p, encoding='utf-8', errors='ignore') as f:
                pass
        except Exception:
            lines = []
        lines = [l.strip() for l in f if l.strip()]
        try:
            pass
        except Exception:
            lines = []
        w(GY + '  lines: ' + R + BRIGHT + str(len(lines)) + R)
        for l in lines[-3:]:
            w('   ' + DIM + l + R)
    else:
        w(GY + '  (file not created yet)' + R)
    pause()

def settings(cfg):
    banner()
    w(B + GOLD + '  SETTINGS' + R)
    rule()
    w(GY + '  cc      : ' + R + BRIGHT + cfg['cc'] + R)
    w(GY + '  proxy   : ' + R + BRIGHT + (cfg['proxy'] or 'none') + R)
    w(GY + '  delay   : ' + R + BRIGHT + str(cfg['delay']) + R)
    w(GY + '  retries : ' + R + BRIGHT + str(cfg['retries']) + R)
    w(GY + '  timeout : ' + R + BRIGHT + str(cfg['timeout']) + R)
    w(GY + '  skip    : ' + R + BRIGHT + ('on' if cfg['skip_probe'] else 'off') + R)
    w(GY + '  proxies : ' + R + BRIGHT + str(len(load_proxies())) + ' in file' + R)
    w(GY + '  arch    : ' + R + BRIGHT + ('x64' if IS_64BIT else 'x86') + R)
    w(GY + '  save    : ' + R + BRIGHT + storage_file() + R)
    w()
    cc = input(GY + '  cc [Enter=keep] : ' + R).strip()
    if cc:
        cc = re.sub('\\D', '', cc)
        if cc:
            cfg['cc'] = cc
    px = input(GY + '  default proxy [Enter=keep, - = clear] : ' + R).strip()
    if px == '-':
        cfg['proxy'] = ''
    elif px:
        cfg['proxy'] = px
    dl = input(GY + '  delay [Enter=keep] : ' + R).strip()
    if dl.isdigit():
        cfg['delay'] = int(dl)
    rt = input(GY + '  retries [Enter=keep] : ' + R).strip()
    if rt.isdigit():
        cfg['retries'] = max(2, int(rt))
    sk = input(GY + '  skip probe on/off [Enter=keep] : ' + R).strip().lower()
    if sk in ('on', 'off'):
        cfg['skip_probe'] = sk == 'on'
    save_cfg(cfg)
    w(OKGOLD + '  saved.' + R)
    pause()

def deps_check(cfg):
    banner()
    w(B + GOLD + '  DEPS / TERMUX' + R)
    rule()
    w(GY + '  python  : ' + R + BRIGHT + sys.version.split()[0] + R)
    w(GY + '  arch    : ' + R + BRIGHT + '%d-bit %s' % (ARCH_BITS, MACHINE) + R)
    w(GY + '  termux  : ' + R + BRIGHT + ('yes' if IS_TERMUX else 'no') + R)
    w(GY + '  curl_cffi: ' + R + (OKGOLD + 'ok' + R if HAVE_CFFI else BURNT + 'missing' + R))
    w(GY + '  requests: ' + R + OKGOLD + 'ok' + R)
    w()
    if not HAVE_CFFI:
        w(AMBER + '  runs without cffi, only weaker TLS fingerprint.' + R)
        if not IS_64BIT:
            w(GY + '  32-bit: cffi wheels are often missing, requests fallback is used.' + R)
        w(GY + '  Termux install:' + R)
        w('    pkg install -y python clang libcurl openssl' + R)
        w('    pip install -U requests curl_cffi' + R)
    if IS_TERMUX:
        w()
        w(GY + '  termux-setup-storage  -> read files from /sdcard' + R)
        w(GY + '  termux-wake-lock      -> keep running in background' + R)
    pause()

def diagnose(cfg):
    banner()
    w(B + GOLD + '  DIAGNOSE' + R)
    rule()
    tr = []
    s = new_session(cfg)
    tk = harvest(s, tr, cfg)
    for l in tr:
        w('  ' + (OKGOLD if '200' in l or 'tok ' in l else GY) + l + R)
    w()
    if tk:
        w(OKGOLD + '  TOKEN OK  src=' + tk['src'] + R)
        w(GY + '  etoken: ' + R + DIM + (tk['etok'][:26] or '-') + R)
        w(GY + '  dhash : ' + R + DIM + (tk['dhash'] or '-') + R)
        w(GY + '  lsd   : ' + R + DIM + (tk['lsd'][:18] or '- (fallback)') + R)
        w(GY + '  posts : ' + R + DIM + ' | '.join((a.split('facebook.com')[-1][:22] for a in tk['actions'])) + R)
        w(GY + '  fields: ' + R + DIM + ', '.join(list(tk['inputs'])[:10]) + R)
    else:
        w(BURNT + '  no token set' + R)
        w(GY + '  cookies: ' + R + DIM + (', '.join(ck(s)) or 'none') + R)
        w(AMBER + '  change proxy or try mobile data.' + R)
    pause()

def export_csv():
    banner()
    w(B + GOLD + '  EXPORT CSV' + R)
    rule()
    if not os.path.exists(ACCOUNTS):
        w(BURNT + '  nothing yet.' + R)
        pause()
        return
    rows = []
    try:
        with open(ACCOUNTS, encoding='utf-8') as f:
            txt = f.read()
        for blk in txt.split('=====')[1:]:
            g = lambda k: (re.search(k + '\\s*:\\s*(.*)', blk) or [None, ''])[1].strip()
            rows.append([g('NUMBER'), g('UID'), g('PASSWORD'), g('STATUS'), g('COOKIE')])
    except Exception as e:
        w(BURNT + '  %s' % e + R)
        pause()
        return
    with open(EXPORT_FILE, 'w', newline='', encoding='utf-8') as f:
        cw = csv.writer(f)
        cw.writerow(['number', 'uid', 'password', 'status', 'cookie'])
        cw.writerows(rows)
    w(OKGOLD + '  %d rows → %s' % (len(rows), EXPORT_FILE) + R)
    pause()

def export_login_sheet():
    banner()
    w(B + GOLD + '  LOGIN SHEET' + R)
    rule()
    if not os.path.exists(ACCOUNTS_J):
        w(BURNT + '  no jsonl yet.' + R)
        pause()
        return
    out = []
    try:
        with open(ACCOUNTS_J, encoding='utf-8') as f:
            for l in f:
                try:
                    try:
                        d = json.loads(l)
                    except Exception:
                        continue
                finally:
                    pass
                if d.get('uid'):
                    out.append([d['number'], d['uid'], d['password'], d.get('name', '')])
    except Exception as e:
        w(BURNT + '  %s' % e + R)
        pause()
        return
    try:
        pass
    except Exception as e:
        w(BURNT + '  %s' % e + R)
        pause()
        return
    with open(LOGIN_SHEET, 'w', newline='', encoding='utf-8') as f:
        cw = csv.writer(f)
        cw.writerow(['number', 'uid', 'password', 'name'])
        cw.writerows(out)
    w(OKGOLD + '  %d rows → %s' % (len(out), LOGIN_SHEET) + R)
    w(GY + '  login with uid + pass in browser → connect IP → SMS code' + R)
    pause()

def collect_numbers(cfg, preset=None):
    if preset:
        return preset
    banner()
    w(B + GOLD + '  NUMBER INPUT' + R)
    rule()
    w(GY + '  one per line, empty line = start' + R)
    w()
    nums = []
    while True:
        try:
            raw = input(BRIGHT + '  Number #%d : ' % (len(nums) + 1) + R).strip()
        except EOFError:
            return nums
        if not raw:
            if nums:
                return nums
            w(BURNT + '  need at least one.' + R)
        else:
            n = norm_number(raw, cfg['cc'])
            if n:
                if n in nums:
                    pass
            w(BURNT + '  bad/dup skipped (+%s).' % cfg['cc'] + R)
            continue
            nums.append(n)
            w(OKGOLD + '  + #%d → +%s' % (len(nums), n) + R)

def load_file_numbers(cfg):
    banner()
    w(B + GOLD + '  LOAD FROM FILE' + R)
    rule()
    w(GY + '  txt/csv, one number per line. /sdcard paths work too.' + R)
    p = input(GY + '  path : ' + R).strip().strip('\'"')
    if not p or not os.path.exists(p):
        w(BURNT + '  not found.' + R)
        pause()
        return []
    nums = []
    try:
        with open(p, errors='ignore') as f:
            for l in f:
                n = norm_number(l, cfg['cc'])
                if n and n not in nums:
                    nums.append(n)
    except Exception as e:
        w(BURNT + '  %s' % e + R)
        pause()
        return []
    try:
        pass
    except Exception as e:
        w(BURNT + '  %s' % e + R)
        pause()
        return []
    w(OKGOLD + '  loaded %d.' % len(nums) + R)
    pause()
    return nums

def run(cfg, preset=None, resume=False):
    if not cfg['password']:
        banner()
        w(BURNT + '  set password first [3].' + R)
        pause()
        return
    nums = collect_numbers(cfg, preset)
    if not nums:
        return
    if resume:
        done = load_done()
        before = len(nums)
        nums = [n for n in nums if n not in done]
        if before != len(nums):
            w(AMBER + '  resume: %d already done skipped.' % (before - len(nums)) + R)
    proxies = load_proxies()
    banner()
    w(B + OKGOLD + '  ENGINE STARTED' + R)
    rule()
    w(GY + '  queue: ' + R + GOLD + str(len(nums)) + R + GY + '  cc: ' + R + BRIGHT + cfg['cc'] + R)
    w(GY + '  proxies: ' + R + BRIGHT + str(len(proxies)) + R + ('' if proxies else AMBER + ' (direct IP)' + R))
    w(GY + '  save : ' + R + DIM + storage_file() + R)
    rule()
    w()
    ok = cf = fail = 0
    for i, num in enumerate(nums, 1):
        w(GY + '  ── [%d/%d] +%s' % (i, len(nums), num) + R)
        sp = Spin('creating account')
        sp.start()
        try:
            r = create_account(num, cfg['password'], cfg, proxies)
        except KeyboardInterrupt:
            sp.stop()
            w(AMBER + '\n  interrupted.' + R)
            break
        except Exception as e:
            r = {'status': 'FAIL', 'name': '-', 'pass': cfg['password'], 'phone': num, 'uid': '', 'cookies': {}, 'err': type(e).__name__}
        sp.stop()
        acc_box(i, r)
        mark_done(num)
        if r['status'] == 'OK':
            ok += 1
        elif r['status'] in ('CONFIRM', 'CHECKPOINT'):
            cf += 1
            push_pending(r)
        else:
            fail += 1
        w()
        if not i < len(nums):
            continue
        d = cfg.get('delay', 8)
        w(GY + '  %ds delay...' % d + R)
        time.sleep(d)
        w()
        continue
    rule('━', WIDTH + 2, GOLD)
    w(B + '  DONE  ' + R + OKGOLD + '%d ready' % ok + R + GY + '  ' + R + BRIGHT + '%d needs code' % cf + R + GY + '  ' + R + BURNT + '%d fail' % fail + R)
    rule('━', WIDTH + 2, GOLD)
    w(GY + '  saved to: ' + R + WH + storage_file() + R)
    w(GY + '  format: +number|uid|password' + R)
    pause()

def confirm_queue(cfg):
    items = load_pending()
    banner()
    w(B + GOLD + '  CONFIRM QUEUE' + R)
    rule()
    if not items:
        w(GY + '  empty.' + R)
        pause()
        return
    w(GY + '  %d pending.  0=skip  q=quit' % len(items) + R)
    w()
    left, done = [], 0
    for idx, it in enumerate(items, 1):
        w(GY + '  ── [%d/%d] +%s  %s' % (idx, len(items), it['phone'], it['name']) + R)
        while True:
            try:
                code = input(BRIGHT + '     code ❯ ' + R).strip()
            except EOFError:
                left.extend(items[idx - 1:])
            else:
                if code.lower() == 'q':
                    left.extend(items[idx - 1:])
                elif code == '0':
                    left.append(it)
                else:
                    if not code.isdigit():
                        w(BURNT + '     digits only.' + R)
                    sp = Spin('confirming')
                    sp.start()
                    res = do_confirm(it, code, cfg)
                    sp.stop()
                    if res['status'] == 'OK':
                        it['uid'] = res.get('uid') or resolve_uid(res.get('cookies', {}), cfg)
                        it['cookies'] = res.get('cookies', {})
                        it['confirmed'] = True
                        store(it, printer_id(), 'OK', '; '.join(('%s=%s' % kv for kv in it['cookies'].items())))
                        p = autosave(it)
                        save_success(it)
                        w(OKGOLD + '     ✔ VERIFIED  UID: %s' % (it['uid'] or '-') + R)
                        if p:
                            w('     ' + OKGOLD + '-> saved: ' + R + DIM + p + R)
                        done += 1
                    else:
                        if res['status'] == 'WRONG':
                            w(BURNT + '     ✘ wrong code' + R)
                        if res['status'] == 'RETRY':
                            w(AMBER + '     ↻ next step' + R)
                        w(BURNT + '     ✘ %s' % res.get('err', '-') + R)
                        left.append(it)
        w()
        continue
    save_pending(left)
    rule('━', WIDTH + 2, GOLD)
    w(B + '  verified: ' + R + OKGOLD + str(done) + R + GY + '  left: ' + R + BRIGHT + str(len(left)) + R)
    rule('━', WIDTH + 2, GOLD)
    pause()

def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('-n', '--numbers', help='numbers file (skip menu)')
    ap.add_argument('-c', '--cc', help='country code')
    ap.add_argument('-p', '--password', help='account password')
    ap.add_argument('-P', '--proxy', help='default proxy')
    ap.add_argument('-d', '--delay', type=int, help='delay seconds')
    ap.add_argument('-r', '--resume', action='store_true', help='skip already processed')
    ap.add_argument('--diag', action='store_true')
    ap.add_argument('--confirm', action='store_true')
    ap.add_argument('--export', action='store_true')
    a = ap.parse_args()
    cfg = load_cfg()
    base_cookies()
    if a.cc:
        cfg['cc'] = re.sub('\\D', '', a.cc) or cfg['cc']
    if a.password:
        cfg['password'] = a.password
    if a.proxy:
        cfg['proxy'] = a.proxy
    if a.delay is not None:
        cfg['delay'] = a.delay
    if a.cc or a.password or a.proxy or a.delay is not None:
        save_cfg(cfg)
    if a.diag:
        diagnose(cfg)
        return
    if a.confirm:
        confirm_queue(cfg)
        return
    if a.export:
        export_csv()
        return
    if a.numbers:
        nums = []
        with open(a.numbers, errors='ignore') as f:
            for l in f:
                n = norm_number(l, cfg['cc'])
                if n and n not in nums:
                    nums.append(n)
        run(cfg, nums, a.resume)
        return
    while True:
        ch = menu(cfg)
        if ch == '1':
            run(cfg)
        elif ch == '2':
            confirm_queue(cfg)
        elif ch == '3':
            change_password(cfg)
        elif ch == '4':
            view_password(cfg)
        elif ch == '5':
            settings(cfg)
        elif ch == '6':
            n = load_file_numbers(cfg)
            if n:
                run(cfg, n)
        elif ch == '7':
            diagnose(cfg)
        elif ch == '8':
            export_csv()
        elif ch == '9':
            export_login_sheet()
        elif ch == 's':
            show_save_path()
        elif ch == 'd':
            deps_check(cfg)
        elif ch == '0':
            clr()
            w(GOLD + '\n  bye\n' + R)
            sys.exit(0)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        w(BURNT + '\n\n  stopped.\n' + R)
        sys.exit(0)
      
