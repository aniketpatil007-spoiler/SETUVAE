"""SETUVA preview with real Twilio Verify OTP. No SMS simulation or fixed codes.
Run from project root: python3 backend/preview_server.py
Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_VERIFY_SERVICE_SID in server env.
This verifies phone possession only; marketplace data remains a local demo.
"""
import base64
import collections
import http.cookies
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent.parent
CHALLENGES = {}
LIMITS = collections.defaultdict(list)
LOCK = threading.Lock()


def configured():
    return all(os.environ.get(k) for k in ('TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN', 'TWILIO_VERIFY_SERVICE_SID'))


def phone_number(raw):
    raw = re.sub(r'[\s()-]', '', str(raw))
    if re.fullmatch(r'[6-9]\d{9}', raw):
        return '+91' + raw
    if re.fullmatch(r'\+91[6-9]\d{9}', raw):
        return raw
    raise ValueError('Enter a valid Indian 10-digit mobile number starting with 6–9 (optional +91).')


def twilio(action, fields):
    sid = os.environ['TWILIO_VERIFY_SERVICE_SID']
    if not re.fullmatch(r'VA[0-9a-fA-F]{32}', sid):
        raise ValueError('SMS service configuration is invalid. Contact the administrator.')
    auth = base64.b64encode((os.environ['TWILIO_ACCOUNT_SID'] + ':' + os.environ['TWILIO_AUTH_TOKEN']).encode()).decode()
    request = urllib.request.Request('https://verify.twilio.com/v2/Services/' + sid + '/' + action,
        data=urllib.parse.urlencode(fields).encode(), headers={'Authorization': 'Basic ' + auth})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def reply(self, status, body, cookie=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/api/otp/status':
            return self.reply(200, {'configured': configured(), 'provider': 'Twilio Verify'})
        # Never expose env files, source files or directory listings.
        if urllib.parse.urlsplit(self.path).path not in ('/', '/index.html'):
            return self.reply(404, {'error': 'Not found'})
        return super().do_GET()

    def do_HEAD(self):
        if urllib.parse.urlsplit(self.path).path not in ('/', '/index.html'):
            return self.reply(404, {'error': 'Not found'})
        return super().do_HEAD()

    def do_POST(self):
        if self.path not in ('/api/otp/send', '/api/otp/verify'):
            return self.reply(404, {'error': 'Not found'})
        # Browser calls must be same-origin; do not enable CORS for OTP.
        origin = self.headers.get('Origin')
        if origin and urllib.parse.urlsplit(origin).netloc != self.headers.get('Host'):
            return self.reply(403, {'error': 'Use OTP from the SETUVA website.'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 2048:
                return self.reply(400, {'error': 'Invalid request'})
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError('Invalid request')
            if not configured():
                return self.reply(503, {'error': 'SMS delivery is not configured. The administrator must set Twilio Verify credentials on the server. No OTP has been sent.'})
            phone = phone_number(body.get('phone', ''))
            now = time.time()
            with LOCK:
                for token in list(CHALLENGES):
                    if CHALLENGES[token]['expires'] < now:
                        del CHALLENGES[token]
                # Per-IP and per-phone abuse limits, shared by send/verify requests.
                for key in ('ip:' + self.client_address[0], 'phone:' + phone):
                    LIMITS[key] = [t for t in LIMITS[key] if t > now - 600]
                    if len(LIMITS[key]) >= 12:
                        return self.reply(429, {'error': 'Too many attempts. Please try again in 10 minutes.'})
                    LIMITS[key].append(now)
            if self.path.endswith('/send'):
                with LOCK:
                    if any(c['phone'] == phone and c['sent'] > now - 60 for c in CHALLENGES.values()):
                        return self.reply(429, {'error': 'Wait 60 seconds before requesting another code.'})
                result = twilio('Verifications', {'To': phone, 'Channel': 'sms'})
                if result.get('status') != 'pending':
                    return self.reply(502, {'error': 'The SMS provider did not accept the request. Please try again.'})
                token = secrets.token_urlsafe(32)
                with LOCK:
                    CHALLENGES[token] = {'phone': phone, 'expires': now + 600, 'sent': now, 'attempts': 0}
                secure = '; Secure' if self.headers.get('X-Forwarded-Proto') == 'https' else ''
                return self.reply(200, {'sent': True, 'message': 'SMS requested. Delivery may take a moment.', 'expiresIn': 600},
                    'anvitti_otp=' + token + '; HttpOnly; SameSite=Strict; Path=/api/otp; Max-Age=600' + secure)
            cookies = http.cookies.SimpleCookie()
            cookies.load(self.headers.get('Cookie', ''))
            token = cookies['anvitti_otp'].value if 'anvitti_otp' in cookies else ''
            with LOCK:
                challenge = CHALLENGES.get(token)
                if not challenge or challenge['phone'] != phone or challenge['expires'] < now:
                    return self.reply(400, {'error': 'Request a new code for this number.'})
                if challenge['attempts'] >= 5:
                    return self.reply(429, {'error': 'Too many incorrect attempts. Request a new code after the cooldown.'})
                challenge['attempts'] += 1
            code = str(body.get('code', ''))
            if not re.fullmatch(r'\d{6}', code):
                return self.reply(400, {'error': 'Enter the 6-digit code from your SMS.'})
            result = twilio('VerificationCheck', {'To': phone, 'Code': code})
            if result.get('status') != 'approved':
                return self.reply(400, {'error': 'Incorrect or expired code. Please try again.'})
            with LOCK:
                CHALLENGES.pop(token, None)
            return self.reply(200, {'verified': True, 'phone': phone},
                'anvitti_otp=; HttpOnly; SameSite=Strict; Path=/api/otp; Max-Age=0')
        except (ValueError, json.JSONDecodeError):
            return self.reply(400, {'error': 'Invalid phone number or request. Use a valid Indian mobile number and 6-digit OTP.'})
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return self.reply(400, {'error': 'The code has expired or the SMS service is unavailable. Request a new code or contact support.'})
            return self.reply(502, {'error': 'SMS provider rejected the request. Check provider setup, trial restrictions and delivery permissions.'})
        except Exception:
            return self.reply(502, {'error': 'SMS service is temporarily unavailable. Please try again later.'})


if __name__ == '__main__':
    print('SETUVA preview on port 8000. SMS configured:', configured(), flush=True)
    ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()
