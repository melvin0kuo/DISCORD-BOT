"""Bot-wide role and recoverable profile. The Cog owns authorization."""
import asyncio
import base64
import json
import logging
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / '.runtime' / 'personas'
NAMES = {'duck': '呱呱', 'si': '祀'}
SI_NAME = '祀・緣緣莊'
MAX_AVATAR = 2 * 1024 * 1024


class PersonaError(RuntimeError):
    pass


class ProfileStore:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.lock = asyncio.Lock()

    def state(self):
        try:
            data = json.loads((self.root / 'state.json').read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {'active': 'duck', 'revision': 0}
        except (OSError, ValueError) as exc:
            raise PersonaError('無法讀取本機人設狀態。') from exc
        if (not isinstance(data, dict) or data.get('active') not in NAMES
                or type(data.get('revision')) is not int or data['revision'] < 0
                or data.get('pending') not in (None, *NAMES)):
            raise PersonaError('本機人設狀態有誤。')
        return data

    def _save(self, data):
        self.root.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(dir=self.root, prefix='persona-', suffix='.tmp')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, self.root / 'state.json')
        finally:
            Path(temp).unlink(missing_ok=True)

    def si_prompt(self):
        try:
            text = (self.root / 'si.txt').read_text(encoding='utf-8-sig').strip()
        except (OSError, ValueError) as exc:
            raise PersonaError('找不到祀的人設。') from exc
        if not text or len(text) > 6000:
            raise PersonaError('祀的人設資料不完整。')
        return text

    def prompt(self, default):
        try:
            return self.si_prompt() if self.state()['active'] == 'si' else default
        except PersonaError as exc:
            logging.getLogger(__name__).warning('Persona unavailable: %s', exc)
            return default

    def si_avatar(self):
        try:
            with (self.root / 'si.jpg').open('rb') as f:
                data = f.read(MAX_AVATAR + 1)
        except OSError as exc:
            raise PersonaError('找不到祀的頭貼。') from exc
        if not data.startswith(b'\xff\xd8\xff') or len(data) > MAX_AVATAR:
            raise PersonaError('祀的頭貼格式不正確。')
        return data

    async def switch(self, user, target, revision):
        if target not in NAMES:
            raise PersonaError('未知人設。')
        async with self.lock:
            old = self.state()
            if old['revision'] != revision:
                raise PersonaError('狀態已變更，請重新開啟 /persona。')
            if old['active'] == target and not old.get('pending'):
                return False
            original = old.get('original')
            if target == 'si':
                self.si_prompt()
                name, avatar = SI_NAME, self.si_avatar()
            if original is None:
                if old['active'] != 'duck' or old.get('pending'):
                    raise PersonaError('未找到呱呱的原始外觀備份，不能安全切換。')
                try:
                    saved = await user.avatar.read() if user.avatar else None
                except Exception as exc:
                    raise PersonaError('原頭貼備份失敗，未修改 Discord。') from exc
                if saved is not None and len(saved) > MAX_AVATAR:
                    raise PersonaError('原頭貼超過備份上限，未修改 Discord。')
                original = {'username': user.name, 'avatar': base64.b64encode(saved).decode() if saved else None}
            if target == 'duck':
                try:
                    name = original['username']
                    saved = original['avatar']
                    avatar = base64.b64decode(saved, validate=True) if saved is not None else None
                except (KeyError, TypeError, ValueError) as exc:
                    raise PersonaError('原始外觀備份損毀，未修改 Discord。') from exc
                if not isinstance(name, str) or not name or (avatar is not None and not 0 < len(avatar) <= MAX_AVATAR):
                    raise PersonaError('原始外觀備份損毀，未修改 Discord。')
            pending = {'active': old['active'], 'revision': revision + 1, 'pending': target, 'original': original}
            try:
                self._save(pending)
            except OSError as exc:
                raise PersonaError('無法保存回復記錄，未修改 Discord。') from exc
            try:
                changed = await user.edit(username=name, avatar=avatar)
                if changed.name != name or (changed.avatar is None) != (avatar is None):
                    raise PersonaError('Discord 回傳的外觀與預期不符。')
                self._save({'active': target, 'revision': revision + 1, 'original': original})
            except Exception as exc:
                status = getattr(exc, 'status', None)
                logging.getLogger(__name__).warning('Persona edit not confirmed (%s, HTTP %s)', type(exc).__name__, status)
                if status == 429:
                    raise PersonaError('Discord 暫時限制更換外觀；人設未切換。稍後再用 /persona。') from exc
                raise PersonaError('外觀更新未能確認，人設暫留原本。請用 /persona 重新確認要套用或恢復的外觀。') from exc
            return True


profiles = ProfileStore()
