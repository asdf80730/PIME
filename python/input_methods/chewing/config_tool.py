#! python3
# Copyright (C) 2016 Hong Jen Yee (PCMan) <pcman.tw@gmail.com>
#
# This library is free software; you can redistribute it and/or
# modify it under the terms of the GNU Lesser General Public
# License as published by the Free Software Foundation; either
# version 2.1 of the License, or (at your option) any later version.
#
# This library is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
# Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public
# License along with this library; if not, write to the Free Software
# Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301  USA

import tornado.ioloop
import tornado.web
import hmac
import sys
import os
import uuid  # use to generate a random auth token
import random
import json

current_dir = os.path.dirname(__file__)

try:
    from input_methods.chewing.chewing_config import chewingConfig
except ModuleNotFoundError:
    from chewing_config import chewingConfig
from libchewing import ChewingContext, CHEWING_DATA_DIR
try:
    from input_methods.chewing.userphrase_migrate import migrate_userphrase_db
except ModuleNotFoundError:
    from userphrase_migrate import migrate_userphrase_db
from ctypes import c_uint, byref, create_string_buffer
from pimepaths import appdata, localappdata, tempdir

config_dir = os.path.join(appdata(), "PIME", "chewing")
localdata_dir = os.path.join(localappdata(), "PIME", "chewing")

COOKIE_ID = "chewing_config_token"

SERVER_TIMEOUT = 120

# the paste-back block is one screen, so each file section keeps only this
# many of its newest lines (see LogsHandler)
LOG_TAIL_LINES = 20

# syspath 參數可包含多個路徑，用 ; 分隔
# 此處把 user 設定檔目錄插入到 system-wide 資料檔路徑前
# 如此使用者變更設定後，可以比系統預設值有優先權
search_paths = ";".join((chewingConfig.getConfigDir(), CHEWING_DATA_DIR)).encode("UTF-8")
user_phrase = chewingConfig.getUserPhrase().encode("UTF-8")
# 先將 0.5.1 的 userphrase_v1 表格帶進 0.12 的四張表，讓下面的唯讀載入也看得到資料
migrate_userphrase_db(chewingConfig.getUserPhrase())
# print(search_paths, user_phrase)
chewing_ctx = ChewingContext(syspath = search_paths, userpath = user_phrase)  # new libchewing context


class BaseHandler(tornado.web.RequestHandler):

    # The cookie must equal this server's random token, not merely be non-empty.
    def get_current_user(self):
        cookie = self.get_cookie(COOKIE_ID)
        if cookie and hmac.compare_digest(cookie.encode("utf-8"), self.settings["access_token"].encode("utf-8")):
            return cookie
        return None

    def _allowed_origins(self):
        port = self.application.port
        return ("127.0.0.1:%d" % port, "localhost:%d" % port)

    def prepare(self):  # called before every request
        # reject DNS-rebinding requests whose Host is not our loopback port
        if self.request.host.lower() not in self._allowed_origins():
            raise tornado.web.HTTPError(403)
        # reject cross-site state-changing requests (CSRF).
        # The login form is posted from a local file (Origin: null), so it is exempt.
        if self.request.method not in ("GET", "HEAD", "OPTIONS") and not isinstance(self, LoginHandler):
            origin = self.request.headers.get("Origin")
            if origin is not None and origin.lower() not in ["http://" + o for o in self._allowed_origins()]:
                raise tornado.web.HTTPError(403)
        if self.current_user:  # only authenticated requests keep the server alive
            self.application.reset_timeout()  # reset the quit server timeout


class NoCacheStaticFileHandler(tornado.web.StaticFileHandler):

    def set_extra_headers(self, path):
        self.set_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.set_header("Pragma", "no-cache")
        self.set_header("Expires", "0")


class KeepAliveHandler(BaseHandler):

    @tornado.web.authenticated
    def get(self):
        # the actual keep-alive is done inside BaseHandler.prepare()
        self.write('{"return":true}')


class ConfigHandler(BaseHandler):

    @tornado.web.authenticated
    def get(self):  # get config
        data = {
            "config": self.load_config(),
            "symbols": self.load_data("symbols.dat"),
            "swkb": self.load_data("swkb.dat"),
        }
        self.write(data)

    @tornado.web.authenticated
    def post(self):  # save config
        data = tornado.escape.json_decode(self.request.body)
        #print(data)
        # ensure the config dir exists
        os.makedirs(config_dir, exist_ok=True)
        # write the config to files
        config = data.get("config", None)
        if config is not None:
            self.save_file("config.json", json.dumps(config, indent=2))
        symbols = data.get("symbols", None)
        if symbols is not None:
            self.save_file("symbols.dat", symbols)
        swkb = data.get("swkb", None)
        if swkb is not None:
            self.save_file("swkb.dat", swkb)
        self.write('{"return":true}')

    def load_config(self):
        config = chewingConfig.toJson()  # the default settings
        try:
            with open(os.path.join(config_dir, "config.json"), "r", encoding="UTF-8") as f:
                # override default values with user config
                config.update(json.load(f))
        except Exception as e:
            print(e)
        return config

    def load_data(self, name):
        try:
            userFile = os.path.join(config_dir, name)
            with open(userFile, "r", encoding="UTF-8") as f:
                return f.read()
        except FileNotFoundError:
            with open(os.path.join(CHEWING_DATA_DIR, name), "r", encoding="UTF-8") as f:
                return f.read()
        except Exception:
            return ""

    def save_file(self, filename, data):
        try:
            with open(os.path.join(config_dir, filename), "w", encoding="UTF-8") as f:
                f.write(data)
                if filename == "symbols":
                    f.write("\n")
        except Exception:
            pass


def _user_phrase_rows():
    """Every user phrase libchewing reports, as {"phrase", "bopomofo"} dicts."""
    phrase_len = c_uint(0)
    bopomofo_len = c_uint(0)
    phrases = []
    chewing_ctx.userphrase_enumerate()
    while chewing_ctx.userphrase_has_next(byref(phrase_len), byref(bopomofo_len)):
        phrase_buf = create_string_buffer(phrase_len.value)
        bopomofo_buf = create_string_buffer(bopomofo_len.value)
        chewing_ctx.userphrase_get(phrase_buf, phrase_len, bopomofo_buf, bopomofo_len)
        phrase = phrase_buf.raw.decode("utf8").strip('\x00')
        bopomofo = bopomofo_buf.raw.decode("utf8").strip('\x00')
        phrases.append({
            "phrase": phrase,
            "bopomofo": bopomofo
        })
    return phrases


def _derive_bopomofo(phrase):
    """The library's own reading of one phrase, "" when it has no answer.

    libchewing answers userphrase_lookup with 1 for a pair it holds and with
    0 when the phrase is missing or the bopomofo is invalid, so only 1 counts
    as an answer. A row whose syllable count differs from the character count
    is no answer either: both fall back to the value typed by hand, so the
    save path below is untouched.
    """
    if not phrase:
        return ""
    for row in _user_phrase_rows():
        if row["phrase"] != phrase:
            continue
        # The dialog stores "_" as the syllable separator while libchewing
        # reports spaces; the space-joined form is what it validates.
        syllables = row["bopomofo"].replace("_", " ").split()
        bopomofo = " ".join(syllables)
        if not chewing_ctx.userphrase_lookup(phrase.encode("utf8"), bopomofo.encode("utf8")):
            return ""
        if len(syllables) != len(phrase):
            return ""
        return bopomofo
    return ""


class UserPhraseHandler(BaseHandler):

    @tornado.web.authenticated
    def get(self):  # get all user phrases
        self.write({"data": _user_phrase_rows()})

    @tornado.web.authenticated
    def post(self):  # add new user phrases or remove existing ones
        data = tornado.escape.json_decode(self.request.body)
        added = data.get("add", [])
        removed = data.get("remove", [])

        # Report the truth to the dialog: userphrase_add returns 1 on success
        # (0/-1 on failure), userphrase_remove returns the number of rows it
        # deleted (0 when the phrase was not found). Ask every call, so one
        # failing item is not masked by a later successful one.
        result = 1

        for item in added:  # add new phrases
            phrase = item["phrase"].encode("utf8")
            bopomofo = item["bopomofo"].encode("utf8")
            if chewing_ctx.userphrase_add(phrase, bopomofo) < 1:
                result = 0

        for item in removed:  # remove existing phrases
            phrase = item["phrase"].encode("utf8")
            bopomofo = item["bopomofo"].encode("utf8")
            if chewing_ctx.userphrase_remove(phrase, bopomofo) < 1:
                result = 0

        self.write({"result": result})


class BopomofoDeriveHandler(BaseHandler):

    @tornado.web.authenticated
    def get(self):  # answer the bopomofo of the phrase in the query string
        self.write({"bopomofo": _derive_bopomofo(self.get_argument("phrase", ""))})


class UserPhraseFileHandler(BaseHandler):

    @tornado.web.authenticated
    def get(self):  # download user phrase file
        user_phrase_file = os.path.join(config_dir, "chewing.sqlite3")
        if not os.path.exists(user_phrase_file):
            raise tornado.web.HTTPError(404)
        self.set_header("Content-Type", "application/force-download")
        self.set_header("Content-Disposition", "attachment; filename=chewing.sqlite3")
        with open(user_phrase_file, "rb") as f:
            try:
                self.write(f.read())
                f.close()
                self.finish()
                return
            except:
                raise tornado.web.HTTPError(404)
        raise tornado.web.HTTPError(500)

    @tornado.web.authenticated
    def post(self):  # upload file
        try:
            temp_user_phrase = os.path.join(config_dir, "chewing_tmp.sqlite3")
            origin_user_phrase = os.path.join(config_dir, "chewing.sqlite3")
            temp_user_phrase_file = open(temp_user_phrase, "wb")
            temp_user_phrase_file.write(self.request.files["import_user_phrase"][0]["body"])
            temp_user_phrase_file.close()
            # error check
            import sqlite3
            conn = sqlite3.connect(temp_user_phrase)
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM config_v1")
            conn.close()

            user_phrase_file = open(origin_user_phrase, "wb")
            user_phrase_file.write(self.request.files["import_user_phrase"][0]["body"])
            user_phrase_file.close()
            os.remove(temp_user_phrase)
            response_html = """
                <script type="text/javascript">
                    alert("匯入詞庫成功！");
                    window.location = "./user_phrase_editor.html";
                </script>
            """
            self.write(response_html)
        except:
            self.write("詞庫格式錯誤，可能檔案損毀或選到錯誤的檔案，請按上一頁返回")

def _log_tail(path):
    """The newest LOG_TAIL_LINES lines of one log file, [] when it is absent."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    return lines[-LOG_TAIL_LINES:]


def _debug_log_dict(path):
    """The module's debug.json as a dict, {} when it was never written.

    python/cinbase/debug.py is the only writer of that file, so for this
    backend the section is normally the empty dict: no second writer is added.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _is_engine_log(name):
    """One file of the rime glog set, by the engine's own naming shape.

    librime writes ``Rime.<appname>.log.<LEVEL>.<date>-<time>.<pid>``, and the
    C++ text service passes an ``appname`` of ``PIME.<machine>.<user>``, so both
    ``Rime.PIME.log.INFO.…`` and ``Rime.PIME.TABLET-….asdf8.log.WARNING.…`` are
    real names in the same folder. Matching on the shape rather than on one
    literal keeps the count true on a host with the longer app name.
    """
    return name.startswith("Rime.") and ".log." in name


def _engine_log_count():
    """How many rime glog files the newest-N prune is bounding in the temp dir."""
    try:
        names = os.listdir(tempdir())
    except OSError:
        return 0
    return sum(1 for name in names if _is_engine_log(name))


class LogsHandler(BaseHandler):
    """The paste-back log text for the settings page, one bounded tail per file.

    Every section is present even when its file is missing — a named empty,
    never an omitted key and never an error — so the page renders one block
    with no branching. The rime engine is a count, not contents: its newest-N
    prune already bounds those files and they are not ours to reformat.
    """

    @tornado.web.authenticated
    def get(self):
        logs_dir = os.path.join(localappdata(), "PIME", "Logs")
        self.write({
            "backendLog": _log_tail(os.path.join(logs_dir, "python_backend.log")),
            "launcherLog": _log_tail(os.path.join(logs_dir, "launcher.log")),
            "debug": _debug_log_dict(os.path.join(chewingConfig.getConfigDir(), "debug.json")),
            "engineLogs": _engine_log_count(),
        })

    # the same authenticated shape as /config: an anonymous non-GET is a 403
    @tornado.web.authenticated
    def post(self):
        self.get()


class LoginHandler(BaseHandler):

    def post(self, page_name):
        token = self.get_argument("token", "")
        # constant-time compare, HttpOnly + SameSite=Strict cookie, 403 on failure
        if not hmac.compare_digest(token.encode("utf-8"), self.settings["access_token"].encode("utf-8")):
            raise tornado.web.HTTPError(403)
        self.set_cookie(COOKIE_ID, token, httponly=True, samesite="Strict")
        if page_name != "user_phrase_editor":
            page_name = "config_tool"
        self.redirect("/{}.html?v={}".format(page_name, token[:8]))


class ConfigApp(tornado.web.Application):

    def __init__(self):
        # generate a new auth token using UUID
        self.access_token = uuid.uuid4().hex
        settings = {
            "access_token": self.access_token, # our custom setting
            "login_url": "/version",
            "debug": False
        }
        handlers = [
            (r"/(.*\.html)", NoCacheStaticFileHandler, {"path": current_dir}),
            (r"/((css|images|js|fonts)/.*)", NoCacheStaticFileHandler, {"path": current_dir}),
            (r"/(version.txt)", NoCacheStaticFileHandler, {"path": os.path.join(current_dir, "../../../")}),
            (r"/config", ConfigHandler),  # main configuration handler
            (r"/user_phrases", UserPhraseHandler),  # user phrase editor
            (r"/bopomofo", BopomofoDeriveHandler),  # bopomofo of one phrase
            (r"/user_phrase_file", UserPhraseFileHandler),  # export user phrase
            (r"/logs", LogsHandler),  # the paste-back log preview
            (r"/keep_alive", KeepAliveHandler),  # keep the api server alive
            (r"/login/(.*)", LoginHandler),  # authentication
        ]
        super().__init__(handlers, **settings)
        self.timeout_handler = None
        self.port = 0

    def launch_browser(self, tool_name):
        user_html = """<html>
    <form id="auth" action="http://127.0.0.1:{PORT}/login/{PAGE_NAME}" method="POST">
        <input type="hidden" name="token" value="{TOKEN}">
    </form>
    <script type="text/javascript">
        document.getElementById("auth").submit();
    </script>
    </html>""".format(PORT=self.port, PAGE_NAME=tool_name, TOKEN=self.access_token)
        # use a local html file to send access token to our service via http POST for authentication.
        os.makedirs(localdata_dir, exist_ok=True)
        filename = os.path.join(localdata_dir, "launch_{}.html".format(tool_name))
        with open(filename, "w") as f:
            f.write(user_html)
            os.startfile(filename)

    def run(self, tool_name):
        # find a port number that's available
        random.seed()
        while True:
            port = random.randint(1025, 65535)
            try:
                self.listen(port, "127.0.0.1")
                break
            except OSError:  # it's possible that the port we want to use is already in use
                continue
        self.port = port

        self.launch_browser(tool_name)

        # setup the main event loop
        loop = tornado.ioloop.IOLoop.current()
        self.timeout_handler = loop.call_later(SERVER_TIMEOUT, self.quit)
        try:
            loop.start()
        finally:
            loop.close()

    def reset_timeout(self):
        loop = tornado.ioloop.IOLoop.current()
        if self.timeout_handler:
            loop.remove_timeout(self.timeout_handler)
            self.timeout_handler = loop.call_later(SERVER_TIMEOUT, self.quit)

    def quit(self):
        # terminate the server process
        tornado.ioloop.IOLoop.current().stop()


def main():
    app = ConfigApp()
    if len(sys.argv) >= 2 and sys.argv[1] == "user_phrase_editor":
        tool_name = "user_phrase_editor"
    else:
        tool_name = "config_tool"
    try:
        app.run(tool_name)
    finally:
        # don't leave the login token lying around on disk
        try:
            os.remove(os.path.join(localdata_dir, "launch_{}.html".format(tool_name)))
        except OSError:
            pass


if __name__ == "__main__":
    main()
