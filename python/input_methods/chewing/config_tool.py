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

import json
import os
import sqlite3
import sys
from ctypes import byref, c_uint, create_string_buffer

from config_server import AuthenticatedHandler, DEFAULT_TIMEOUT, HTTPError, SettingsServer
from pimepaths import appdata, localappdata

try:
    from input_methods.chewing.chewing_config import chewingConfig
except ModuleNotFoundError:
    from chewing_config import chewingConfig
try:
    from input_methods.chewing.userphrase_migrate import migrate_userphrase_db
except ModuleNotFoundError:
    from userphrase_migrate import migrate_userphrase_db

COOKIE_ID = "chewing_config_token"
SERVER_TIMEOUT = DEFAULT_TIMEOUT


def open_chewing_context():
    """Migrate legacy v1 userphrase data and open a libchewing context."""
    from libchewing import CHEWING_DATA_DIR, ChewingContext

    # syspath 參數可包含多個路徑，用 ; 分隔
    # 此處把 user 設定檔目錄插入到 system-wide 資料檔路徑前
    # 如此使用者變更設定後，可以比系統預設值有優先權
    search_paths = ";".join((chewingConfig.getConfigDir(), CHEWING_DATA_DIR)).encode("UTF-8")
    user_phrase = chewingConfig.getUserPhrase().encode("UTF-8")
    # 先將 0.5.1 的 userphrase_v1 表格帶進 0.12 的四張表，讓下面的唯讀載入也看得到資料
    migrate_userphrase_db(chewingConfig.getUserPhrase())
    return ChewingContext(syspath=search_paths, userpath=user_phrase)


def _load_config(config_dir):
    config = chewingConfig.toJson()  # the default settings
    try:
        with open(os.path.join(config_dir, "config.json"), "r", encoding="UTF-8") as f:
            # override default values with user config
            config.update(json.load(f))
    except Exception as e:
        print(e)
    return config


def _load_data(config_dir, name):
    from libchewing import CHEWING_DATA_DIR

    try:
        user_file = os.path.join(config_dir, name)
        with open(user_file, "r", encoding="UTF-8") as f:
            return f.read()
    except FileNotFoundError:
        with open(os.path.join(CHEWING_DATA_DIR, name), "r", encoding="UTF-8") as f:
            return f.read()
    except Exception:
        return ""


def _save_file(config_dir, filename, data):
    try:
        with open(os.path.join(config_dir, filename), "w", encoding="UTF-8") as f:
            f.write(data)
            if filename == "symbols":
                f.write("\n")
    except Exception:
        pass


def _user_phrase_rows(chewing_ctx):
    """Every user phrase libchewing reports, as {"phrase", "bopomofo"} dicts."""
    phrase_len = c_uint(0)
    bopomofo_len = c_uint(0)
    phrases = []
    chewing_ctx.userphrase_enumerate()
    while chewing_ctx.userphrase_has_next(byref(phrase_len), byref(bopomofo_len)):
        phrase_buf = create_string_buffer(phrase_len.value)
        bopomofo_buf = create_string_buffer(bopomofo_len.value)
        chewing_ctx.userphrase_get(phrase_buf, phrase_len, bopomofo_buf, bopomofo_len)
        phrase = phrase_buf.raw.decode("utf8").strip("\x00")
        bopomofo = bopomofo_buf.raw.decode("utf8").strip("\x00")
        phrases.append({
            "phrase": phrase,
            "bopomofo": bopomofo,
        })
    return phrases


def _derive_bopomofo(chewing_ctx, phrase):
    """The library's own reading of one phrase, "" when it has no answer.

    libchewing answers userphrase_lookup with 1 for a pair it holds and with
    0 when the phrase is missing or the bopomofo is invalid, so only 1 counts
    as an answer. A row whose syllable count differs from the character count
    is no answer either: both fall back to the value typed by hand, so the
    save path below is untouched.
    """
    if not phrase:
        return ""
    for row in _user_phrase_rows(chewing_ctx):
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


class UserPhraseFileHandler(AuthenticatedHandler):

    def initialize(self, config_dir):
        self._config_dir = config_dir

    def get(self):  # download user phrase file
        user_phrase_file = os.path.join(self._config_dir, "chewing.sqlite3")
        if not os.path.exists(user_phrase_file):
            raise HTTPError(404)
        self.set_header("Content-Type", "application/force-download")
        self.set_header("Content-Disposition", "attachment; filename=chewing.sqlite3")
        with open(user_phrase_file, "rb") as f:
            try:
                self.write(f.read())
                self.finish()
                return
            except Exception:
                raise HTTPError(404)

    def post(self):  # upload file
        try:
            temp_user_phrase = os.path.join(self._config_dir, "chewing_tmp.sqlite3")
            origin_user_phrase = os.path.join(self._config_dir, "chewing.sqlite3")
            body = self.request.files["import_user_phrase"][0]["body"]
            with open(temp_user_phrase, "wb") as temp_file:
                temp_file.write(body)
            # error check
            conn = sqlite3.connect(temp_user_phrase)
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM config_v1")
            finally:
                conn.close()

            with open(origin_user_phrase, "wb") as origin_file:
                origin_file.write(body)
            os.remove(temp_user_phrase)
            response_html = """
                <script type="text/javascript">
                    alert("匯入詞庫成功！");
                    window.location = "./user_phrase_editor.html";
                </script>
            """
            self.write(response_html)
        except Exception:
            self.write("詞庫格式錯誤，可能檔案損毀或選到錯誤的檔案，請按上一頁返回")


def create_server(
    *,
    chewing_ctx=None,
    config_dir=None,
    localdata_dir=None,
    logs_dir=None,
):
    """Build the SettingsServer for chewing without import-time side effects."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    resolved_config_dir = config_dir if config_dir is not None else os.path.join(appdata(), "PIME", "chewing")
    resolved_localdata_dir = (
        localdata_dir if localdata_dir is not None else os.path.join(localappdata(), "PIME", "chewing")
    )
    ctx = open_chewing_context() if chewing_ctx is None else chewing_ctx

    server = SettingsServer(
        cookie_id=COOKIE_ID,
        default_page="config_tool",
        allowed_pages=("config_tool", "user_phrase_editor"),
        config_dir=resolved_config_dir,
        localdata_dir=resolved_localdata_dir,
        static_routes=[
            (r"/(.*\.html)", current_dir),
            (r"/((css|images|js|fonts)/.*)", current_dir),
        ],
        timeout=SERVER_TIMEOUT,
        logs_dir=logs_dir,
    )

    @server.get("/config")
    def get_config(_query):
        return {
            "config": _load_config(resolved_config_dir),
            "symbols": _load_data(resolved_config_dir, "symbols.dat"),
            "swkb": _load_data(resolved_config_dir, "swkb.dat"),
        }

    @server.post("/config")
    def save_config(data):
        os.makedirs(resolved_config_dir, exist_ok=True)
        config = data.get("config", None)
        if config is not None:
            _save_file(resolved_config_dir, "config.json", json.dumps(config, indent=2))
        symbols = data.get("symbols", None)
        if symbols is not None:
            _save_file(resolved_config_dir, "symbols.dat", symbols)
        swkb = data.get("swkb", None)
        if swkb is not None:
            _save_file(resolved_config_dir, "swkb.dat", swkb)
        return None

    @server.get("/user_phrases")
    def get_user_phrases(_query):
        return {"data": _user_phrase_rows(ctx)}

    @server.post("/user_phrases")
    def update_user_phrases(data):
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
            if ctx.userphrase_add(phrase, bopomofo) < 1:
                result = 0

        for item in removed:  # remove existing phrases
            phrase = item["phrase"].encode("utf8")
            bopomofo = item["bopomofo"].encode("utf8")
            if ctx.userphrase_remove(phrase, bopomofo) < 1:
                result = 0

        return {"result": result}

    @server.get("/bopomofo")
    def derive_bopomofo(query):
        return {"bopomofo": _derive_bopomofo(ctx, query.get("phrase", ""))}

    server.add_handler(r"/user_phrase_file", UserPhraseFileHandler, {"config_dir": resolved_config_dir})
    return server


def build_app(**kwargs):
    return create_server(**kwargs).build_application()


def main(argv=None):
    args = sys.argv if argv is None else argv
    tool_name = "user_phrase_editor" if len(args) >= 2 and args[1] == "user_phrase_editor" else "config_tool"
    server = create_server()
    server.run(tool_name)


if __name__ == "__main__":
    main()
