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
import sys

try:
    from cinbase.config import CIN_BASE_CONFIG, CONFIG_RECORDS, selKeys
except ModuleNotFoundError:
    from config import CIN_BASE_CONFIG, CONFIG_RECORDS, selKeys

from config_server import DEFAULT_TIMEOUT, SettingsServer

COOKIE_ID = "cinbase_config_token"
SERVER_TIMEOUT = DEFAULT_TIMEOUT

_DATA_FILES = (
    ("symbols", "symbols.dat"),
    ("swkb", "swkb.dat"),
    ("fsymbols", "fsymbols.dat"),
    ("phrase", "userphrase.dat"),
    ("flangs", "flangs.dat"),
    ("extendtable", "extendtable.dat"),
)


def _load_cindata(cfg, json_dir):
    cfg.load()
    CinDict = {}
    CinDict["checj"] = ["checj.json", "mscj3.json", "mscj3-ext.json", "cj-ext.json", "cnscj.json", "thcj.json", "newcj3.json", "cj5.json", "newcj.json", "scj6.json", "cj-fast.json"]
    CinDict["chephonetic"] = ["thphonetic.json", "CnsPhonetic.json", "bpmf.json"]
    CinDict["chearray"] = ["tharray.json", "array30.json", "ar30-big.json", "array40.json"]
    CinDict["chedayi"] = ["thdayi.json", "dayi4.json", "dayi3.json"]
    CinDict["cheez"] = ["ez.json", "ezsmall.json", "ezmid.json", "ezbig.json"]
    CinDict["chepinyin"] = ["thpinyin.json", "pinyin.json", "roman.json"]
    CinDict["chesimplex"] = ["simplecj.json", "simplex.json", "simplex5.json"]
    CinDict["cheliu"] = ["liu.json"]
    CinDict["chebihua"] = ["CnsStroke.json"]
    json_file = CinDict[cfg.imeDirName][cfg.selCinType]

    datafile = os.path.join(json_dir, json_file)
    if os.path.exists(datafile):
        try:
            with open(datafile, "r", encoding="UTF-8") as f:
                jsondata = json.load(f)
                return jsondata["cincount"]
        except Exception as e:
            print(e)
    return None


def _load_data(config_dir, data_dir, name):
    try:
        user_file = os.path.join(config_dir, name)
        with open(user_file, "r", encoding="UTF-8") as f:
            return f.read()
    except FileNotFoundError:
        with open(os.path.join(data_dir, name), "r", encoding="UTF-8") as f:
            return f.read()
    except Exception:
        return ""


def _save_file(config_dir, filename, data):
    target = os.path.join(config_dir, filename)
    tmp_target = target + ".tmp"
    try:
        with open(tmp_target, "w", encoding="UTF-8") as f:
            f.write(data)
        os.replace(tmp_target, target)
    except Exception:
        try:
            if os.path.exists(tmp_target):
                os.remove(tmp_target)
        except Exception:
            pass


def create_server(
    ime_dir_name,
    *,
    cfg=None,
    config_dir=None,
    localdata_dir=None,
    logs_dir=None,
):
    """Build the SettingsServer for one cinbase Service without side effects."""
    active_cfg = CIN_BASE_CONFIG if cfg is None else cfg
    active_cfg.imeDirName = ime_dir_name

    current_dir = os.path.abspath(os.path.dirname(__file__))
    resolved_config_dir = config_dir if config_dir is not None else active_cfg.getConfigDir()
    resolved_localdata_dir = localdata_dir if localdata_dir is not None else resolved_config_dir
    current_ime_config_dir = active_cfg.getDefaultConfigDir()
    current_ime_dir = os.path.join(current_ime_config_dir, os.path.pardir)
    data_dir = os.path.join(current_dir, "data")
    json_dir = os.path.join(current_dir, "json")

    server = SettingsServer(
        cookie_id=COOKIE_ID,
        default_page="config",
        allowed_pages=("config", "user_phrase_editor"),
        config_dir=resolved_config_dir,
        localdata_dir=resolved_localdata_dir,
        static_routes=[
            (r"/(.*\.html|config.js)", current_ime_config_dir),
            (r"/(.*\.htm)", os.path.join(current_dir, "config")),
            (r"/((css|fonts|images|js)/.*)", os.path.join(current_dir, "config")),
            (r"/(icon.ico)", current_ime_dir),
        ],
        timeout=SERVER_TIMEOUT,
        logs_dir=logs_dir,
    )

    @server.get("/config")
    def get_config(_query):
        active_cfg.load()
        data = {
            "imename": active_cfg.imeDirName,
            "config": active_cfg.toJson(),
            # the one record list, so the page derives its controls and
            # defaults from it instead of restating them (ticket 02); the
            # rows arrive as the ConfigRecord fields, read by name
            "records": [record._asdict() for record in CONFIG_RECORDS],
            "selKeys": list(selKeys),
            "cincount": _load_cindata(active_cfg, json_dir),
        }
        for key, filename in _DATA_FILES:
            data[key] = _load_data(resolved_config_dir, data_dir, filename)
        return data

    @server.post("/config")
    def save_config(data):
        os.makedirs(resolved_config_dir, exist_ok=True)
        config = data.get("config", None)
        if config is not None:
            _save_file(resolved_config_dir, "config.json", json.dumps(config, sort_keys=True, indent=4))
        for key, filename in _DATA_FILES:
            value = data.get(key, None)
            if value is not None:
                _save_file(resolved_config_dir, filename, value)
        return None

    return server


def build_app(ime_dir_name, **kwargs):
    return create_server(ime_dir_name, **kwargs).build_application()


def main(argv=None):
    args = sys.argv if argv is None else argv
    tool_name = "user_phrase_editor" if len(args) >= 2 and args[1] == "user_phrase_editor" else "config"
    server = create_server(args[2])
    server.run(tool_name)


if __name__ == "__main__":
    main()
