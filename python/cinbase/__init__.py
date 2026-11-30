#! python3
# Architecture and design by asdf80730.
# Implementation generated with AI assistance from omp (Qwen3.8-Flash-Next):
# the hook-partial-reply dispatcher, the shared TableHolder policy and the
# named CONFIG_RECORDS reads on top of the upstream engine.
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

from keycodes import *  # for VK_XXX constants
import os.path
import time
import opencc  # OpenCC 繁體簡體中文轉換

import io
import sys
import copy
import ctypes
import winsound
import threading
from ctypes import windll
from .cin import Cin
from .rcin import RCin
from .hcin import HCin
from .swkb import swkb
from .symbols import symbols
from .dsymbols import dsymbols
from .fsymbols import fsymbols
from .msymbols import msymbols
from .flangs import flangs
from .phrase import phrase
from .userphrase import userphrase
from .emoji import emoji
from .extendtable import extendtable
import concurrent.futures
from .config import SWITCH_LANG_WITH_BOTH_SHIFT, SWITCH_LANG_WITH_LEFT_SHIFT, SWITCH_LANG_WITH_RIGHT_SHIFT
from .config import DEF_FONT_NAME, DEF_LEAD_IN_KEY
from .config import CONFIG_RECORDS
from .cintablebase import CinTableBase

from .debug import Debug
from .candidate_view import CandidateView, Move
from .wildcard_query import WildcardQuery
from . import capabilities

CHINESE_MODE = 1
ENGLISH_MODE = 0
FULLSHAPE_MODE = 1
HALFSHAPE_MODE = 0
# The one install-time answer: the leaf ``python/logflag.py`` parses the
# launcher's child env ``PIME_LOGGING`` once into ``LOGGING_ENABLED`` (see
# there); the debug.json writer below follows it.  An un-installed tree
# carries no such env, so this keeps the present ``False`` the Linux suites
# rely on.
from logflag import LOGGING_ENABLED as DEBUG_MODE

# shift + space 熱鍵的 GUID
SHIFT_SPACE_GUID = "{f1dae0fb-8091-44a7-8a0c-3082a1515447}"
TF_MOD_SHIFT = 0x0004

# 選單項目和語言列按鈕的 command ID
ID_SWITCH_LANG = 1
ID_SWITCH_SHAPE = 2
ID_SETTINGS = 3
ID_MODE_ICON = 4
ID_WEBSITE = 5
ID_BUGREPORT = 6
ID_FORUM = 7
ID_MOEDICT = 8
ID_DICT = 9
ID_SIMPDICT = 10
ID_LITTLEDICT = 11
ID_PROVERBDICT = 12
ID_OUTPUT_SIMP_CHINESE = 13

# 多功能前導字元可選字元對應的虛擬鍵碼 (issue #525)；英數字元的鍵碼就是其碼位。
LEAD_IN_KEY_CODES = {
    '`': VK_OEM_3, '~': VK_OEM_3,
    "'": VK_OEM_7, '"': VK_OEM_7,
    ';': VK_OEM_1, ':': VK_OEM_1,
    ',': VK_OEM_COMMA, '<': VK_OEM_COMMA,
    '.': VK_OEM_PERIOD, '>': VK_OEM_PERIOD,
    '-': VK_OEM_MINUS, '_': VK_OEM_MINUS,
    '=': VK_OEM_PLUS, '+': VK_OEM_PLUS,
    '/': VK_OEM_2, '?': VK_OEM_2,
    '[': VK_OEM_4, '{': VK_OEM_4,
    ']': VK_OEM_6, '}': VK_OEM_6,
    '\\': VK_OEM_5, '|': VK_OEM_5,
    ' ': VK_SPACE,
}

# 聯想字視窗使用數字列直接選字的碼表 (issue #710)：大易與行列30 不需要按 Shift
PLAIN_SELKEY_IMES = ("chedayi", "cheliu")


class CinBase:
    def __init__(self):
        self.cinbasecurdir = os.path.abspath(os.path.dirname(__file__))
        self.icondir = os.path.join(os.path.dirname(__file__), "icons")
        self.candselKeys = "1234567890"

        with io.open(os.path.join(os.path.dirname(__file__), "data", "emoji.json"), 'r', encoding='utf8') as fs:
            self.emoji = emoji(fs)

        self.emojimenulist = ["表情符號", "圖形符號", "其它符號", "雜錦符號", "交通運輸", "調色盤"]
        self.hcinFileList = ["thphonetic.json", "CnsPhonetic.json", "bpmf.json"]

    # 初始化輸入行為設定
    def initTextService(self, cbTS, TextService):
        cbTS.TextService = TextService
        cbTS.TextService.setSelKeys(cbTS, self.candselKeys)
        # 使用 OpenCC 繁體中文轉簡體
        cbTS.opencc = None

        cbTS.keyboardLayout = 0
        cbTS.selKeys = "1234567890"
        cbTS.langMode = -1
        cbTS.shapeMode = -1
        cbTS.switchPageWithSpace = False
        cbTS.outputSimpChinese = False
        cbTS.enableSwitchTCSC = True
        cbTS.hidePromptMessages = True
        cbTS.autoClearCompositionChar = False
        cbTS.playSoundWhenNonCand = False
        cbTS.directShowCand = False
        cbTS.directCommitSymbol = False
        cbTS.directCommitSymbolList = ["，", "。", "、", "；", "？", "！"]
        cbTS.bracketSymbolList = ["「」", "『』", "［］", "【】", "〖〗", "〔〕", "﹝﹞", "（）", "﹙﹚", "〈〉", "《》", "＜＞", "﹤﹥", "｛｝", "﹛﹜"]
        cbTS.ignorePrivateUseArea = True
        cbTS.directOutMSymbols = True
        cbTS.fullShapeSymbols = False
        cbTS.directOutFSymbols = False
        cbTS.easySymbolsWithShift = False
        cbTS.shiftLetterSwitchToEnglish = False
        cbTS.enableShiftSpace = True
        cbTS.shiftSpaceRegistered = False
        cbTS.showPhrase = False
        cbTS.sortByPhrase = False
        cbTS.intelligentSelect = False
        cbTS.intelligentSelectRecent = False
        cbTS.intelligentSelectContext = False
        cbTS.compositionBufferMode = False
        cbTS.autoMoveCursorInBrackets = False
        cbTS.imeReverseLookup = False
        cbTS.homophoneQuery = False
        cbTS.userExtendTable = False
        cbTS.reLoadTable = False
        cbTS.priorityExtendTable = False
        cbTS.messageDurationTime = 3

        cbTS.selDayiSymbolCharType = 0
        cbTS.lastKeyDownTime = 0.0
        cbTS.lastKeyEvent = None

        cbTS.menucandidates = []
        cbTS.smenucandidates = []
        cbTS.wildcardQuery = WildcardQuery()

        cbTS.candidateView = CandidateView()

        cbTS.emojitype = 0
        cbTS.prevmenutypelist = []

        cbTS.compositionBufferString = ""
        cbTS.compositionBufferCursor = 0
        cbTS.compositionBufferType = "default"
        cbTS.compositionBufferChar = {}
        cbTS.compositionBufferMenuItem = ""
        cbTS.tempengcandidates = []
        cbTS.keyUsedState = False
        cbTS.selcandmode = False

        cbTS.initCinBaseState = False
        cbTS.showmenu = False
        cbTS.switchmenu = False
        cbTS.closemenu = True
        cbTS.tempEnglishMode = False
        cbTS.multifunctionmode = False
        cbTS.menumode = False
        cbTS.emojimenumode = False
        cbTS.menusymbolsmode = False
        cbTS.ctrlsymbolsmode = False
        cbTS.fullsymbolsmode = False
        cbTS.phrasemode = False
        cbTS.isSelKeysChanged = False
        cbTS.isLangModeChanged = False
        cbTS.isShapeModeChanged = False
        cbTS.isShowCandidates = False
        cbTS.isShowPhraseCandidates = False
        cbTS.isShowMessage = False
        cbTS.canSetCommitString = True
        cbTS.canSetPhraseCommitString = False
        cbTS.canUseSelKey = True
        cbTS.canUseSpaceAsPageKey = True
        cbTS.endKeyList = []
        cbTS.useEndKey = False
        cbTS.useDayiSymbols = False
        cbTS.dayisymbolsmode = False
        cbTS.autoShowCandWhenMaxChar = False
        cbTS.lastCommitString = ""
        cbTS.lastCompositionCharLength = 0
        cbTS.menutype = 0
        cbTS.resetMenuCand = False
        cbTS.keepComposition = False
        cbTS.keepType = ""

        cbTS.homophonemode = False
        cbTS.homophoneselpinyinmode = False
        cbTS.homophoneChar = ""
        cbTS.homophoneStr = ""
        cbTS.isHomophoneChardefs = False
        cbTS.homophonecandidates = []

        cbTS.showMessageOnKeyUp = False
        cbTS.hideMessageOnKeyUp = False
        cbTS.onKeyUpMessage = ""
        # 單按 Shift 的中英文切換狀態 (issue #394)：key-down 與 key-up 兩側共用
        cbTS.shiftTapPending = False
        cbTS.shiftTapTime = 0.0
        cbTS.shiftTapCount = 0
        cbTS.shiftToggleHandled = False
        # 多功能前導字元與 Ctrl 符號擷取 (issue #525/#826)，由 applyConfig 套用設定值
        cbTS.leadInKey = DEF_LEAD_IN_KEY
        cbTS.enableCtrlSymbols = True
        cbTS.reLoadCinTable = False
        cbTS.RCinFileNotExist = False
        cbTS.capsStates = True if self.getKeyState(VK_CAPITAL) else False

        cbTS.bopomofolist = []
        for i in range(0x3105,0x311A):
            cbTS.bopomofolist.append(chr(i))
        for i in range(0x3127,0x312A):
            cbTS.bopomofolist.append(chr(i))
        for i in range(0x311A,0x3127):
            cbTS.bopomofolist.append(chr(i))
        cbTS.bopomofolist.append(chr(0x02D9))
        cbTS.bopomofolist.append(chr(0x02CA))
        cbTS.bopomofolist.append(chr(0x02C7))
        cbTS.bopomofolist.append(chr(0x02CB))

        if DEBUG_MODE:
            cbTS.debug = Debug(cbTS.imeDirName)
            cbTS.debugLog = cbTS.debug.loadDebugLog()

    # 讓 Shift + Space 熱鍵的註冊狀態跟隨設定 (issue #844)：
    # 啟用期間切換設定即時註冊/除名；未註冊時空白鍵直接送給應用程式
    def syncShiftSpaceHotkey(self, cbTS):
        if not cbTS.isActivated:
            return
        if cbTS.enableShiftSpace and not cbTS.shiftSpaceRegistered:
            cbTS.addPreservedKey(VK_SPACE, TF_MOD_SHIFT, SHIFT_SPACE_GUID); # shift + space
            cbTS.shiftSpaceRegistered = True
        elif not cbTS.enableShiftSpace and cbTS.shiftSpaceRegistered:
            cbTS.removePreservedKey(SHIFT_SPACE_GUID); # shift + space
            cbTS.shiftSpaceRegistered = False


    # 輸入法被使用者啟用
    def onActivate(self, cbTS):
        cfg = cbTS.cfg
        # 離開輸入法期間設定可能已更改，先套用新設定再決定熱鍵 (issue #844)
        cfg.update()
        if cfg.isConfigChanged(cbTS.configVersion):
            self.applyConfig(cbTS)
        # 向系統宣告 Shift + Space 這個組合為特殊用途 (全半形切換)
        # 當 Shift + Space 被按下的時候，onPreservedKey() 會被呼叫
        # 使用者可在設定裡取消這個熱鍵 (issue #844)，未註冊時空白鍵直接送給應用程式
        self.syncShiftSpaceHotkey(cbTS)

        # 切換中英文
        icon_name = "chi.ico" if cbTS.langMode == CHINESE_MODE else "eng.ico"
        cbTS.addButton("switch-lang",
            icon=os.path.join(self.icondir, icon_name),
            tooltip="中英文切換",
            commandId=ID_SWITCH_LANG
        )

        # Windows 8 以上已取消語言列功能，改用 systray IME mode icon
        if cbTS.client.isWindows8Above:
            if cbTS.langMode == CHINESE_MODE:
                if cbTS.shapeMode == FULLSHAPE_MODE:
                    if cbTS.outputSimpChinese:
                        icon_name = "sim_full_capson.ico" if cbTS.capsStates else "sim_full_capsoff.ico"
                    else:
                        icon_name = "chi_full_capson.ico" if cbTS.capsStates else "chi_full_capsoff.ico"
                else:
                    if cbTS.outputSimpChinese:
                        icon_name = "sim_half_capson.ico" if cbTS.capsStates else "sim_half_capsoff.ico"
                    else:
                        icon_name = "chi_half_capson.ico" if cbTS.capsStates else "chi_half_capsoff.ico"
            else:
                if cbTS.shapeMode == FULLSHAPE_MODE:
                    icon_name = "eng_full_capson.ico" if cbTS.capsStates else "eng_full_capsoff.ico"
                else:
                    icon_name = "eng_half_capson.ico" if cbTS.capsStates else "eng_half_capsoff.ico"

            cbTS.addButton("windows-mode-icon",
                icon=os.path.join(self.icondir, icon_name),
                tooltip="中英文切換",
                commandId=ID_MODE_ICON
            )

            # 啟動時預設停用中文輸入
            cbTS.setKeyboardOpen(not cfg.disableOnStartup)

        # 切換全半形
        icon_name = "full.ico" if cbTS.shapeMode == FULLSHAPE_MODE else "half.ico"
        cbTS.addButton("switch-shape",
            icon = os.path.join(self.icondir, icon_name),
            tooltip = "全形/半形切換",
            commandId = ID_SWITCH_SHAPE
        )

        # 設定
        cbTS.addButton("settings",
            icon = os.path.join(self.icondir, "config.ico"),
            tooltip = "設定",
            type = "menu"
        )


    # 使用者離開輸入法
    def onDeactivate(self, cbTS):
        cbTS.lastKeyDownTime = 0.0
        cbTS.lastKeyEvent = None
        cbTS.isLangModeChanged = False
        # 向系統宣告移除 Shift + Space 這個組合鍵用途 (全半形切換)
        cbTS.removePreservedKey(SHIFT_SPACE_GUID); # shift + space
        cbTS.shiftSpaceRegistered = False

        cbTS.removeButton("switch-lang")
        cbTS.removeButton("switch-shape")
        cbTS.removeButton("settings")
        if cbTS.client.isWindows8Above:
            cbTS.removeButton("windows-mode-icon")

        if hasattr(cbTS, 'swkb'):
            del cbTS.swkb
        if hasattr(cbTS, 'symbols'):
            del cbTS.symbols
        if hasattr(cbTS, 'fsymbols'):
            del cbTS.fsymbols
        if hasattr(cbTS, 'flangs'):
            del cbTS.flangs
        if hasattr(cbTS, 'userphrase'):
            del cbTS.userphrase
        if hasattr(cbTS, 'msymbols'):
            del cbTS.msymbols
        if hasattr(cbTS, 'extendtable'):
            del cbTS.extendtable
        if hasattr(cbTS, 'dsymbols'):
            del cbTS.dsymbols

        if hasattr(cbTS, 'cin'):
            cbTS.cin.saveCountFile(force=True)


    # 使用者按下按鍵，在 app 收到前先過濾那些鍵是輸入法需要的。
    # return True，系統會呼叫 onKeyDown() 進一步處理這個按鍵
    # return False，表示我們不需要這個鍵，系統會原封不動把按鍵傳給應用程式
    def filterKeyDown(self, cbTS, keyEvent, CinTable, RCinTable, HCinTable):
        charCode = keyEvent.charCode
        charStr = chr(charCode)

        # 紀錄最後一次按下的鍵和按下的時間，在 filterKeyUp() 中要用
        if cbTS.lastKeyDownTime == 0.0 or cbTS.lastKeyEvent is None or cbTS.lastKeyEvent.keyCode != keyEvent.keyCode:
            cbTS.lastKeyDownTime = time.time()
        cbTS.lastKeyEvent = keyEvent
        cbTS.isLangModeChanged = False

        # 單按 Shift 切換中英文 (issue #394)：PuTTY 之類的宿主不送 key-up，
        # 所以 key-down 這一側也要能完成這一次輕點：
        #   * 按下 Shift 只記下起點；
        #   * 之後第一個「Shift 已放開」的按鍵代表一次單一輕點，此時切換；
        #   * Shift 仍按住代表它是修飾鍵，不切換。
        # key-up 有送達時由 filterKeyUp() 先完成，shiftToggleHandled 保證只切一次。
        if keyEvent.keyCode == VK_SHIFT:
            if not cbTS.shiftTapPending:
                cbTS.shiftTapPending = True
                cbTS.shiftToggleHandled = False
                cbTS.shiftTapTime = time.time()
                cbTS.shiftTapCount = 1
            elif keyEvent.repeatCount <= 1:
                # 同一完成點前的再一次輕點；自動重複 (repeatCount > 1) 不另計
                cbTS.shiftTapCount += 1
        elif cbTS.shiftTapPending:
            if not keyEvent.isKeyDown(VK_SHIFT) and not cbTS.shiftToggleHandled:
                if self.completeShiftTap(cbTS, time.time() - cbTS.shiftTapTime):
                    cbTS.shiftToggleHandled = True
            cbTS.shiftTapPending = False

        if CinTable.loading or not getattr(cbTS, 'cin', None):
            return True

        # 使用者開始輸入，還沒送出前的編輯區內容稱 composition string
        # isComposing() 是 False，表示目前編輯區是空的
        # 若正在編輯中文，則任何按鍵我們都需要送給輸入法處理，直接 return True
        # 另外，若使用 "`" key 輸入特殊符號，可能會有編輯區是空的
        # 但選字清單開啟，輸入法需要處理的情況
        if cbTS.isComposing() or cbTS.showCandidates:
            return True

        if cbTS.showPhrase and cbTS.phrasemode and cbTS.isShowPhraseCandidates:
            return True

        # --------------   以下都是「沒有」正在輸入中文的狀況   --------------

        # 如果按下 Alt，可能是應用程式熱鍵，輸入法不做處理
        if keyEvent.isKeyDown(VK_MENU):
            if cbTS.isShowMessage:
                cbTS.hideMessageOnKeyUp = True
            return False

        # 如果按下 Ctrl 鍵
        if keyEvent.isKeyDown(VK_CONTROL):
            # 若按下的是指定的符號鍵，輸入法需要處理此按鍵 (issue #826：可由設定關閉)
            if self.isCtrlSymbolsChar(keyEvent.keyCode) and cbTS.langMode == CHINESE_MODE and cbTS.enableCtrlSymbols:
                return True
            else:
                if cbTS.isShowMessage:
                    cbTS.hideMessageOnKeyUp = True
                return False

        # 若按下 Shift 鍵
        # 注意：onKeyDown 裡任何要在 idle(未組字、未開選字視窗)狀態處理
        # Shift+按鍵的分支，都必須在這裡領取該按鍵(return True)，否則
        # compositionBufferMode 且非 directShowCand 的半形 idle 狀態下
        # 按鍵會在此交還給應用程式，onKeyDown 的分支形同虛設
        if keyEvent.isKeyDown(VK_SHIFT):
            if cbTS.langMode == CHINESE_MODE and not keyEvent.isKeyDown(VK_CONTROL):
                # 若開啟 Shift 快速輸入符號，輸入法需要處理此按鍵
                if cbTS.easySymbolsWithShift and self.isLetterChar(keyEvent.keyCode):
                    return True
                # 若開啟 Shift 輸入全形標點，輸入法需要處理此按鍵
                if cbTS.fullShapeSymbols and (self.isSymbolsChar(keyEvent.keyCode) or self.isNumberChar(keyEvent.keyCode)):
                    return True
                # 若萬用字元使用*，輸入法需要處理*按鍵
                if cbTS.selWildcardChar == '*' and keyEvent.keyCode == 0x38:
                    return True
                # 若開啟 Shift+字母直接切英文，輸入法需要處理此按鍵(issue #890)
                if cbTS.shiftLetterSwitchToEnglish and not cbTS.imeDirName == "cheez" and self.isLetterChar(keyEvent.keyCode):
                    return True
                if not cbTS.isComposing() and cbTS.compositionBufferMode and not cbTS.directShowCand and cbTS.shapeMode == HALFSHAPE_MODE:
                    return False

        # 不論中英文模式，NumPad 都允許直接輸入數字，輸入法不處理
        if keyEvent.isKeyToggled(VK_NUMLOCK): # NumLock is on
            # if this key is Num pad 0-9, +, -, *, /, pass it back to the system
            if keyEvent.keyCode >= VK_NUMPAD0 and keyEvent.keyCode <= VK_DIVIDE:
                if cbTS.isShowMessage:
                    cbTS.hideMessageOnKeyUp = True
                return False # bypass IME

        # 不管中英文模式，只要是全形可見字元或空白，輸入法都需要進一步處理(半形轉為全形)
        if cbTS.shapeMode == FULLSHAPE_MODE:
            if keyEvent.isPrintableChar() or keyEvent.keyCode == VK_SPACE:
                return True
            else:
                if cbTS.isShowMessage and not keyEvent.isKeyDown(VK_SHIFT):
                    cbTS.hideMessageOnKeyUp = True
                return False


        # --------------   以下皆為半形模式   --------------

        # 如果是英文半形模式，輸入法不做任何處理
        if cbTS.langMode == ENGLISH_MODE:
            if cbTS.isShowMessage and not keyEvent.isKeyDown(VK_SHIFT):
                cbTS.hideMessageOnKeyUp = True
            return False


        # --------------   以下皆為中文模式   --------------
        if cbTS.imeDirName == "chepinyin":
            if len(cbTS.compositionChar) == 0 and charStr in cbTS.endKeyList:
                return False

        # 中文模式下，當中文編輯區是空的，輸入法只需處理倉頡字根
        # 檢查按下的鍵是否為倉頡字根
        if cbTS.cin.isInKeyName(chr(keyEvent.charCode).lower()):
            return True

        # 中文模式下，當中文編輯區是空的，且不是預設鍵盤,輸入法需處理其它鍵盤所定義的字根
        # 檢查按下的鍵是否為其它鍵盤定義的字根
        if not cbTS.keyboardLayout == 0:
            if chr(keyEvent.charCode).lower() in cbTS.kbtypelist[cbTS.keyboardLayout]:
                return True

        # 中文模式下，若按下多功能前導字元，讓輸入法進行處理 (issue #525)
        if self.isLeadInKey(cbTS, keyEvent):
            return True


        if cbTS.useDayiSymbols:
            if cbTS.selDayiSymbolCharType == 0:
                if keyEvent.isKeyDown(VK_OEM_PLUS):
                    return True
            else:
                if keyEvent.isKeyDown(VK_OEM_7):
                    return True

        # 其餘狀況一律不處理，原按鍵輸入直接送還給應用程式
        if cbTS.isShowMessage and not keyEvent.isKeyDown(VK_SHIFT):
            cbTS.hideMessageOnKeyUp = True
        return False

    def onKeyDown(self, cbTS, keyEvent, CinTable, RCinTable, HCinTable):
        charCode = keyEvent.charCode
        keyCode = keyEvent.keyCode
        charStr = chr(charCode)
        charStrLow = charStr.lower()
        # 多功能前導字元 (issue #525)：本次的按鍵處理一律以設定的前導字元比對
        leadInKey = cbTS.leadInKey

        # 載入狀態直接取自 CinTableBase 的 future (issue #639)：只有 future 還沒完成時
        # 才是「正在載入」，已完成/未排定的載入不再重複觸發提示訊息。
        pending = CinTable.loading
        if pending:
            if not cbTS.client.isUiLess:
                cbTS.isShowMessage = True
                cbTS.showMessage('正在載入輸入法碼表，請稍候...', cbTS.messageDurationTime)
            return True
        if not getattr(cbTS, 'cin', None):
            return True
        if cbTS.isShowMessage:
            # 載入完成後的第一個按鍵就把殘留的提示訊息收掉
            cbTS.isShowMessage = False
            cbTS.hideMessage()

        # 每個按鍵都重新取得 CapsLock 狀態 (issue #683)：宿主漏送 key-up 時狀態也不會卡住
        cbTS.capsStates = True if self.getKeyState(VK_CAPITAL) else False

        # 選字鍵列先同步 (issue #463/#539)，小鍵盤與後面的選字判定共用同一列
        self.syncSelKeys(cbTS)

        # NumPad 某些狀況允許輸入法處理
        if keyEvent.isKeyToggled(VK_NUMLOCK): # NumLock is on
            # if this key is Num pad 0-9, +, -, *, /, pass it back to the system
            if keyEvent.keyCode >= VK_NUMPAD0 and keyEvent.keyCode <= VK_DIVIDE:
                if not cbTS.compositionBufferMode or cbTS.showCandidates:
                    # 右側數字鍵在候選清單開著時也是選字鍵 (issue #730)，
                    # + - * / 等其它小鍵盤鍵照舊直接交給應用程式
                    if self.matchSelKey(cbTS, keyEvent, charCode, charStr) is None:
                        return True # bypass IME

        if cbTS.compositionBufferMode and not cbTS.isComposing():
            cbTS.compositionBufferType = "default"
            cbTS.compositionBufferChar = {}

        if cbTS.langMode == ENGLISH_MODE:
            if cbTS.isComposing() or cbTS.showCandidates:
                cbTS.tempEnglishMode = True
        else:
            cbTS.tempEnglishMode = False

        if cbTS.tempEnglishMode:
            if not cbTS.showCandidates and keyEvent.isPrintableChar() and not keyEvent.isKeyDown(VK_CONTROL):
                if cbTS.shapeMode == HALFSHAPE_MODE:
                    cbTS.compositionBufferType = "english"
                    self.setCompositionBufferString(cbTS, charStr, 0)
                else:
                    if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                        cStr = self.SymbolscharCodeToFullshape(charCode)
                    else:
                        cStr = self.charCodeToFullshape(cbTS, charCode, keyCode)
                    cbTS.compositionBufferType = "fullshape"
                    self.setCompositionBufferString(cbTS, cStr, 0)
                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)

        # 鍵盤對映 (注音)
        if not cbTS.keyboardLayout == 0 and charStr.lower() in cbTS.kbtypelist[cbTS.keyboardLayout] and not cbTS.tempEnglishMode:
            if not keyEvent.isKeyDown(VK_SHIFT) and not keyEvent.isKeyDown(VK_CONTROL):
                charIndex = cbTS.kbtypelist[cbTS.keyboardLayout].index(charStr.lower())
                charStr = cbTS.kbtypelist[0][charIndex]
                charStrLow = charStr.lower()

        # 選字鍵列已在小鍵盤處理前同步過 (syncSelKeys)

        if cbTS.autoMoveCursorInBrackets:
            if cbTS.compositionBufferMode and keyEvent.isPrintableChar() and not keyEvent.isKeyDown(VK_SPACE):
                if len(cbTS.compositionBufferString) >= 2 and cbTS.compositionBufferCursor >= 2:
                    self.moveCursorInBrackets(cbTS)

        candidates = []
        cbTS.wildcardQuery.begin_event()
        cbTS.canSetCommitString = True
        cbTS.keyUsedState = False

        if cbTS.isShowMessage:
            cbTS.isShowMessage = False
            cbTS.hideMessage()

        # 多功能前導字元 ---------------------------------------------------------
        if cbTS.multifunctionmode:
            cbTS.canUseSelKey = True

        if cbTS.langMode == CHINESE_MODE and not cbTS.showmenu:
            if len(cbTS.compositionChar) == 0 and charStr == leadInKey and not cbTS.imeDirName == "cheez":
                cbTS.compositionChar += charStr
                if cbTS.compositionBufferMode:
                    self.setCompositionBufferString(cbTS, cbTS.compositionChar, 0)
                else:
                    cbTS.setCompositionString(cbTS.compositionChar)
                if not cbTS.hidePromptMessages and not cbTS.client.isUiLess:
                    cbTS.isShowMessage = True
                    cbTS.showMessageOnKeyUp = True
                    cbTS.onKeyUpMessage = '多功能前導字元'
                cbTS.multifunctionmode = True
            elif len(cbTS.compositionChar) == 1 and cbTS.multifunctionmode:
                if charStrLow == 'm' or charStrLow == 'u' or charStrLow == 'e':
                    cbTS.compositionChar += charStr.upper()
                    if cbTS.compositionBufferMode:
                        self.setCompositionBufferString(cbTS, charStr.upper(), 0)
                    else:
                        cbTS.setCompositionString(cbTS.compositionChar)
                    if charStrLow == 'm':
                        cbTS.multifunctionmode = False
                        cbTS.closemenu = False
                    elif charStrLow == 'e':
                        cbTS.multifunctionmode = False
                        cbTS.closemenu = False
                        cbTS.emojimenumode = True
                elif self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                    if cbTS.imeDirName == "chedayi":
                        if charStr in "'[]-\\":
                            cbTS.canUseSelKey = False
                    else:
                        if self.isNumberChar(keyCode):
                            cbTS.canUseSelKey = False
                    cbTS.compositionChar += charStr
            elif len(cbTS.compositionChar) > 1 and cbTS.multifunctionmode:
                if cbTS.msymbols.isInCharDef(cbTS.compositionChar[1:] + charStr):
                    if cbTS.imeDirName == "chedayi":
                        if charStr in "'[]-\\":
                            cbTS.canUseSelKey = False
                    cbTS.menusymbolsmode = False
                    cbTS.compositionChar += charStr
                elif cbTS.compositionChar[:2] == leadInKey + 'U':
                    if keyCode >= 0x30 and keyCode <= 0x46:
                        cbTS.compositionChar += charStr.upper()
                        if cbTS.compositionBufferMode:
                            self.setCompositionBufferString(cbTS, charStr.upper(), 0)
                        else:
                            cbTS.setCompositionString(cbTS.compositionChar)
                elif cbTS.compositionChar[:2] == leadInKey * 2:
                    if self.isLeadInKey(cbTS, keyEvent):
                        cbTS.compositionChar += charStr

            if len(cbTS.compositionChar) == 3 and cbTS.multifunctionmode:
                if cbTS.compositionChar == leadInKey * 3:
                    cbTS.compositionChar = leadInKey + 'M'
                    if cbTS.compositionBufferMode:
                        self.setCompositionBufferString(cbTS, cbTS.compositionChar, 1)
                    else:
                        cbTS.setCompositionString(cbTS.compositionChar)
                    cbTS.multifunctionmode = False
                    cbTS.closemenu = False

        if cbTS.multifunctionmode:
            # 按下 ESC 鍵
            if keyCode == VK_ESCAPE and (cbTS.showCandidates or len(cbTS.compositionChar) > 0):
                if cbTS.compositionBufferMode:
                    removeStringLength = len(cbTS.compositionChar) - 1 if cbTS.menusymbolsmode else len(cbTS.compositionChar)
                    self.removeCompositionBufferString(cbTS, removeStringLength, True)
                self.resetComposition(cbTS)
                return True
            # 刪掉一個字根
            elif keyCode == VK_BACK:
                if cbTS.compositionString != '':
                    if cbTS.compositionBufferMode:
                        removeStringLength = len(cbTS.compositionChar) - 1 if cbTS.menusymbolsmode else 1
                        self.removeCompositionBufferString(cbTS, removeStringLength, True)
                        cbTS.compositionChar = cbTS.compositionChar[:-len(cbTS.compositionChar)] if cbTS.menusymbolsmode else cbTS.compositionChar[:-1]
                    else:
                        cbTS.setCompositionString(cbTS.compositionString[:-1])
                        cbTS.compositionChar = cbTS.compositionChar[:-1]
                    cbTS.setCandidateCursor(0)
                    cbTS.candidateView.reset_position()
                    if cbTS.compositionChar == '':
                        self.resetComposition(cbTS)
                        return True
            elif keyCode == VK_RETURN and cbTS.menusymbolsmode and cbTS.isComposing() and not cbTS.showCandidates:
                cbTS.setCommitString(cbTS.compositionString)
                self.resetComposition(cbTS)
                self.resetCompositionBuffer(cbTS)

            # Unicode 編碼字元超過 6 + 2 個
            if cbTS.compositionChar[:2] == leadInKey + 'U' and len(cbTS.compositionChar) > 8:
                if cbTS.compositionBufferMode:
                    self.removeCompositionBufferString(cbTS, 1, True)
                else:
                    cbTS.setCompositionString(cbTS.compositionString[:-1])
                cbTS.compositionChar = cbTS.compositionChar[:-1]

            if cbTS.msymbols.isInCharDef(cbTS.compositionChar[1:]) and cbTS.closemenu and len(cbTS.compositionChar) >= 2:
                candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar[1:])
                if cbTS.compositionBufferMode:
                    if charStr == leadInKey and cbTS.menusymbolsmode == True:
                        cbTS.compositionBufferType = "msymbols"
                        commitStr = ""
                        if cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in candidates:
                            commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                        elif cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in candidates:
                            commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                        strLength = len(commitStr)
                        if strLength >= 1:
                            for cStr in commitStr:
                                strLength -= 1
                                cChar = cbTS.compositionChar[commitStr.index(cStr)] if cbTS.compositionChar[0] != cbTS.leadInKey else cbTS.compositionChar[commitStr.index(cStr) + 1]
                                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cChar, cbTS.compositionBufferCursor - strLength)
                        self.resetComposition(cbTS)
                        cbTS.menusymbolsmode = False
                        cbTS.multifunctionmode = True
                        cbTS.compositionChar = leadInKey
                        self.setCompositionBufferString(cbTS, charStr, 1 if cbTS.directShowCand and not cbTS.directOutMSymbols else 0)
                    else:
                        if len(cbTS.compositionBufferString) >= 2:
                            prevStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                            if prevStr == candidates[0]:
                                self.removeCompositionBufferString(cbTS, 1, True)
                        cbTS.compositionBufferType = "msymbols"
                        self.setCompositionBufferString(cbTS, candidates[0], 1)
                else:
                    if charStr == leadInKey and cbTS.menusymbolsmode == True:
                        commitStr = cbTS.compositionString
                        self.resetComposition(cbTS)

                        if cbTS.directOutMSymbols:
                            cbTS.setCommitString(commitStr)
                            cbTS.keepComposition = True
                            cbTS.keepType = "menusymbols"

                        cbTS.menusymbolsmode = False
                        cbTS.multifunctionmode = True
                        cbTS.compositionChar = leadInKey
                        cbTS.setCompositionString(leadInKey)
                        if cbTS.directOutMSymbols:
                            return True
                    else:
                        cbTS.setCompositionString(candidates[0])
                    cbTS.setCompositionCursor(len(cbTS.compositionString))

        if cbTS.multifunctionmode and not cbTS.menusymbolsmode and cbTS.directCommitSymbol:
            if cbTS.msymbols.isInCharDef(cbTS.compositionChar[1:]):
                cbTS.menusymbolsmode = True
        elif cbTS.multifunctionmode and cbTS.menusymbolsmode and cbTS.directCommitSymbol and keyEvent.isPrintableChar():
            if not cbTS.msymbols.isInCharDef(cbTS.compositionChar[1:] + charStr) and cbTS.cin.isInKeyName(charStrLow):
                if not cbTS.compositionBufferMode:
                    cbTS.setCommitString(cbTS.compositionString)
                    self.resetComposition(cbTS)
                    cbTS.keepComposition = True
                else:
                    cbTS.compositionBufferType = "msymbols"
                    commitStrList = cbTS.msymbols.getCharDef(cbTS.compositionChar[1:])
                    commitStr = ""
                    if cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in commitStrList:
                        commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                    elif cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in commitStrList:
                        commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                    strLength = len(commitStr)
                    if strLength >= 1:
                        for cStr in commitStr:
                            strLength -= 1
                            cChar = cbTS.compositionChar[commitStr.index(cStr)] if cbTS.compositionChar[0] != cbTS.leadInKey else cbTS.compositionChar[commitStr.index(cStr) + 1]
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cChar, cbTS.compositionBufferCursor - strLength)
                    self.resetComposition(cbTS)
                    cbTS.menusymbolsmode = False
        elif cbTS.multifunctionmode and not cbTS.menusymbolsmode and not cbTS.directCommitSymbol:
            if cbTS.msymbols.isInCharDef(cbTS.compositionChar[1:]):
                cbTS.menusymbolsmode = True

        # 輕鬆輸入法進入選單模式
        if cbTS.langMode == CHINESE_MODE and cbTS.imeDirName == "cheez" and cbTS.compositionChar + charStrLow == 'menu':
            cbTS.compositionChar = leadInKey + 'M'
            if cbTS.compositionBufferMode:
                self.setCompositionBufferString(cbTS, cbTS.compositionChar, 3)
            else:
                cbTS.setCompositionString(cbTS.compositionChar)
            cbTS.multifunctionmode = False
            cbTS.closemenu = False


        # 功能選單 ----------------------------------------------------------------
        if cbTS.langMode == CHINESE_MODE and (cbTS.compositionChar == leadInKey + "M" or cbTS.compositionChar == leadInKey + "E"):
            menu_OutputSimpChinese = "輸出繁體" if cbTS.outputSimpChinese else "輸出簡體"
            menu_fullShapeSymbols = "☑ Shift 輸入全形標點" if cbTS.fullShapeSymbols else "☐ Shift 輸入全形標點"
            menu_easySymbolsWithShift = "☑ Shift 快速輸入符號" if cbTS.easySymbolsWithShift else "☐ Shift 快速輸入符號"
            menu_autoClearCompositionChar = "☑ 拆錯字碼時自動清除輸入字串" if cbTS.autoClearCompositionChar else "☐ 拆錯字碼時自動清除輸入字串"
            menu_playSoundWhenNonCand = "☑ 拆錯字碼時發出警告嗶聲提示" if cbTS.playSoundWhenNonCand else "☐ 拆錯字碼時發出警告嗶聲提示"
            menu_showPhrase = "☑ 輸出字串後顯示聯想字詞" if cbTS.showPhrase else "☐ 輸出字串後顯示聯想字詞"
            menu_sortByPhrase = "☑ 優先以聯想字詞排序候選清單" if cbTS.sortByPhrase else "☐ 優先以聯想字詞排序候選清單"
            menu_intelligentSelect = "☑ 智慧選字" if cbTS.intelligentSelect else "☐ 智慧選字"
            menu_intelligentSelectRecent = "☑ 智慧選字：近期選字優先" if cbTS.intelligentSelectRecent else "☐ 智慧選字：近期選字優先"
            menu_intelligentSelectContext = "☑ 智慧選字：前一字上下文" if cbTS.intelligentSelectContext else "☐ 智慧選字：前一字上下文"
            menu_supportWildcard = "☑ 萬用字元查詢" if cbTS.supportWildcard else "☐ 萬用字元查詢"
            menu_imeReverseLookup = "☑ 反查輸入字根" if cbTS.imeReverseLookup else "☐ 反查輸入字根"
            menu_homophoneQuery = "☑ 同音字查詢" if cbTS.homophoneQuery else "☐ 同音字查詢"

            if cbTS.imeDirName == "chephonetic":
                cbTS.smenucandidates = [menu_fullShapeSymbols, menu_easySymbolsWithShift, menu_autoClearCompositionChar, menu_playSoundWhenNonCand, menu_showPhrase, menu_sortByPhrase, menu_imeReverseLookup, menu_homophoneQuery]
                cbTS.smenuitems =  ["fullShapeSymbols", "easySymbolsWithShift", "autoClearCompositionChar", "playSoundWhenNonCand", "showPhrase", "sortByPhrase", "imeReverseLookup", "homophoneQuery"]
            elif cbTS.imeDirName == "cheez":
                cbTS.smenucandidates = [menu_autoClearCompositionChar, menu_playSoundWhenNonCand, menu_showPhrase, menu_sortByPhrase, menu_supportWildcard, menu_imeReverseLookup]
                cbTS.smenuitems = ["autoClearCompositionChar", "playSoundWhenNonCand", "showPhrase", "sortByPhrase", "supportWildcard", "imeReverseLookup"]
            elif capabilities.has_menu_items(cbTS.imeDirName):
                # 功能開關 menu = the common items plus the items the Capability
                # roster (cinbase/capabilities.py) declares for this Service, in
                # roster order; display strings are looked up by item name.
                menu_strings = {
                    "fullShapeSymbols": menu_fullShapeSymbols,
                    "easySymbolsWithShift": menu_easySymbolsWithShift,
                    "autoClearCompositionChar": menu_autoClearCompositionChar,
                    "playSoundWhenNonCand": menu_playSoundWhenNonCand,
                    "showPhrase": menu_showPhrase,
                    "sortByPhrase": menu_sortByPhrase,
                    "intelligentSelect": menu_intelligentSelect,
                    "intelligentSelectRecent": menu_intelligentSelectRecent,
                    "intelligentSelectContext": menu_intelligentSelectContext,
                    "supportWildcard": menu_supportWildcard,
                    "imeReverseLookup": menu_imeReverseLookup,
                    "homophoneQuery": menu_homophoneQuery,
                }
                cbTS.smenuitems = list(capabilities.menu_items_for(cbTS.imeDirName))
                cbTS.smenucandidates = [menu_strings[item] for item in cbTS.smenuitems]
            else:
                cbTS.smenucandidates = [menu_fullShapeSymbols, menu_easySymbolsWithShift, menu_autoClearCompositionChar, menu_playSoundWhenNonCand, menu_showPhrase, menu_sortByPhrase, menu_supportWildcard, menu_imeReverseLookup, menu_homophoneQuery]
                cbTS.smenuitems = ["fullShapeSymbols", "easySymbolsWithShift", "autoClearCompositionChar", "playSoundWhenNonCand", "showPhrase", "sortByPhrase", "supportWildcard", "imeReverseLookup", "homophoneQuery"]

            if not cbTS.closemenu:
                cbTS.setCandidateCursor(0)
                cbTS.candidateView.reset_position()

                # 大易須更換選字鍵：跟隨本輸入法設定的選字鍵列 (issue #463/#539)
                if cbTS.imeDirName == "chedayi":
                    selKeys = cbTS.cfg.getSelKeys()
                    cbTS.selKeys = selKeys
                    if not self.candselKeys == selKeys:
                        self.candselKeys = selKeys
                        cbTS.TextService.setSelKeys(cbTS, self.candselKeys)
                        cbTS.isShowCandidates = True
                        cbTS.isSelKeysChanged = True

                if not cbTS.emojimenumode:
                    cbTS.menutype = 0
                    menu = ["功能設定", menu_OutputSimpChinese, "功能開關", "特殊符號", "注音符號", "外語文字", "表情符號"]
                    cbTS.setCandidateList(menu)
                else:
                    cbTS.menutype = 7
                    cbTS.setCandidateList(self.emojimenulist)

                cbTS.menucandidates = cbTS.candidateList
                cbTS.prevmenutypelist = []
                cbTS.showmenu = True

            if cbTS.showmenu:
                cbTS.menumode = True
                cbTS.closemenu = False
                candidates = cbTS.menucandidates
                view = cbTS.candidateView
                view.refresh(candidates)
                candCursor = view.cursor


                # 候選清單分頁
                cbTS.setCandidateList(list(view.page_items))
                if not cbTS.isSelKeysChanged:
                    cbTS.setShowCandidates(True)
                cbTS.resetMenuCand = False
                itemName = ""

                # 選單按鍵處理
                if keyCode == VK_UP:  # 游標上移
                    view.move(Move.UP)
                elif keyCode == VK_DOWN:  # 游標下移
                    view.move(Move.DOWN)
                elif keyCode == VK_LEFT:  # 游標左移
                    view.move(Move.LEFT)
                elif keyCode == VK_RIGHT:  # 游標右移
                    view.move(Move.RIGHT)
                elif keyCode == VK_HOME:  # Home 鍵
                    view.move(Move.HOME)
                elif keyCode == VK_END:  # End 鍵
                    view.move(Move.END)
                elif keyCode == VK_PRIOR:  # Page UP 鍵
                    view.move(Move.PAGE_UP)
                elif keyCode == VK_NEXT:  # Page Down 鍵
                    view.move(Move.PAGE_DOWN)
                elif keyCode == VK_ESCAPE: # ESC 鍵
                    cbTS.showmenu = False
                    cbTS.emojimenumode = False
                    cbTS.menutype = 0
                    cbTS.prevmenutypelist = []
                    if cbTS.compositionBufferMode:
                        self.removeCompositionBufferString(cbTS, len(cbTS.compositionChar), True)
                    self.resetComposition(cbTS)
                elif self.isInSelKeys(cbTS, charCode) and not keyEvent.isKeyDown(VK_SHIFT): # 使用選字鍵執行項目或輸出候選字
                    index = cbTS.selKeys.index(charStr)
                    if index < view.page_size and index < len(cbTS.candidateList):
                        view.select(index)
                        candCursor = view.cursor
                        itemName = cbTS.candidateList[candCursor]
                        cbTS.switchmenu = True
                elif keyCode == VK_RETURN:  # 按下 Enter 鍵
                    itemName = cbTS.candidateList[candCursor]
                    cbTS.switchmenu = True
                elif keyCode == VK_SPACE: # 按下空白鍵
                    if cbTS.switchPageWithSpace:
                        view.move(Move.PAGE_DOWN, wrap=True)
                    else:
                        itemName = cbTS.candidateList[candCursor]
                        cbTS.switchmenu = True
                elif keyCode == VK_BACK:
                    if cbTS.prevmenutypelist:
                        prevmenutype, snapshot = cbTS.prevmenutypelist.pop()
                        cbTS.menutype = prevmenutype
                        self.switchMenuCand(cbTS, prevmenutype)
                        view.load(cbTS.menucandidates, snapshot.page, snapshot.cursor)

                # 選單切換及執行
                if cbTS.switchmenu and not itemName == "":
                    cbTS.switchmenu = False
                    if cbTS.menutype == 0 and itemName == "功能開關": # 切至功能開關頁面
                        cbTS.menucandidates = cbTS.smenucandidates
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, 1)
                    elif cbTS.menutype == 0 and itemName == "特殊符號": # 切至特殊符號頁面
                        cbTS.menucandidates = cbTS.symbols.getKeyNames()
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, 2)
                    elif cbTS.menutype == 0 and itemName == "注音符號": # 切至注音符號頁面
                        cbTS.menucandidates = cbTS.bopomofolist
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, 4)
                    elif cbTS.menutype == 0 and itemName == "外語文字": # 切至外語文字頁面
                        cbTS.menucandidates = cbTS.flangs.getKeyNames()
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, 5)
                    elif cbTS.menutype == 0 and itemName == "表情符號": # 切至表情符號頁面
                        cbTS.menucandidates = self.emojimenulist
                        if not cbTS.emojimenumode:
                            cbTS.resetMenuCand = self.switchMenuType(cbTS, 7)
                        else:
                            cbTS.resetMenuCand = self.switchMenuType(cbTS, 7, record=False)
                    elif cbTS.menutype == 0: # 執行主頁面其它項目
                        menu = ["功能設定", menu_OutputSimpChinese, "功能開關", "特殊符號", "注音符號", "外語文字", "表情符號"]
                        i = menu.index(itemName)
                        self.onMenuCommand(cbTS, i, 0)
                        if cbTS.compositionBufferMode:
                            self.removeCompositionBufferString(cbTS, len(cbTS.compositionChar), True)
                        cbTS.resetMenuCand = self.closeMenuCand(cbTS)
                    elif cbTS.menutype == 1: # 執行功能開關頁面項目
                        i = cbTS.smenucandidates.index(itemName)
                        self.onMenuCommand(cbTS, i, 1)
                        if cbTS.compositionBufferMode:
                            self.removeCompositionBufferString(cbTS, len(cbTS.compositionChar), True)
                        cbTS.resetMenuCand = self.closeMenuCand(cbTS)
                    elif cbTS.menutype == 2: # 切至特殊符號子頁面
                        if cbTS.compositionBufferMode:
                            cbTS.compositionBufferMenuItem = cbTS.candidateList[candCursor]
                        cbTS.menucandidates = cbTS.symbols.getCharDef(cbTS.candidateList[candCursor])
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, 3)
                    elif cbTS.menutype == 3: # 執行特殊符號子頁面項目
                        if cbTS.compositionBufferMode:
                            self.removeCompositionBufferString(cbTS, len(cbTS.compositionChar), True)
                            self.setCompositionBufferString(cbTS, cbTS.candidateList[candCursor], 0)
                            cbTS.compositionBufferType = "menusymbols"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionBufferMenuItem, cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(cbTS.candidateList[candCursor])
                        cbTS.resetMenuCand = self.closeMenuCand(cbTS)
                    elif cbTS.menutype == 4: # 執行注音符號頁面項目
                        if cbTS.compositionBufferMode:
                            self.removeCompositionBufferString(cbTS, len(cbTS.compositionChar), True)
                            self.setCompositionBufferString(cbTS, cbTS.candidateList[candCursor], 0)
                            cbTS.compositionBufferType = "menubopomofo"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, 'none', cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(cbTS.candidateList[candCursor])
                        cbTS.resetMenuCand = self.closeMenuCand(cbTS)
                    elif cbTS.menutype == 5: # 切至外語文字子頁面
                        if cbTS.compositionBufferMode:
                            cbTS.compositionBufferMenuItem = cbTS.candidateList[candCursor]
                        cbTS.menucandidates = cbTS.flangs.getCharDef(cbTS.candidateList[candCursor])
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, 6)
                    elif cbTS.menutype == 6: # 執行外語文字子頁面項目
                        if cbTS.compositionBufferMode:
                            self.removeCompositionBufferString(cbTS, len(cbTS.compositionChar), True)
                            self.setCompositionBufferString(cbTS, cbTS.candidateList[candCursor], 0)
                            cbTS.compositionBufferType = "menuflangs"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionBufferMenuItem, cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(cbTS.candidateList[candCursor])
                        cbTS.resetMenuCand = self.closeMenuCand(cbTS)
                    elif cbTS.menutype == 7: # 切換至表情符號分類頁面
                        menutype = 8
                        i = self.emojimenulist.index(cbTS.candidateList[candCursor])
                        if i == 0:
                            cbTS.emojitype = 0
                            cbTS.menucandidates = self.emoji.emoticons_keynames
                        elif i == 1:
                            cbTS.emojitype = 1
                            cbTS.menucandidates = self.emoji.pictographs_keynames
                        elif i == 2:
                            cbTS.emojitype = 2
                            cbTS.menucandidates = self.emoji.miscellaneous_keynames
                        elif i == 3:
                            cbTS.emojitype = 3
                            cbTS.menucandidates = self.emoji.dingbats_keynames
                        elif i == 4:
                            cbTS.emojitype = 4
                            cbTS.menucandidates = self.emoji.transport_keynames
                        elif i == 5:
                            cbTS.emojitype = 5
                            cbTS.menucandidates = self.emoji.modifiercolor
                            menutype = 9
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, menutype)
                    elif cbTS.menutype == 8: # 切換至表情符號分類子頁面
                        if cbTS.emojitype == 0:
                            if cbTS.compositionBufferMode:
                                cbTS.compositionBufferMenuItem = "emoticons," + cbTS.candidateList[candCursor]
                            cbTS.menucandidates = self.emoji.getCharDef("emoticons", cbTS.candidateList[candCursor])
                        elif cbTS.emojitype == 1:
                            if cbTS.compositionBufferMode:
                                cbTS.compositionBufferMenuItem = "pictographs," + cbTS.candidateList[candCursor]
                            cbTS.menucandidates = self.emoji.getCharDef("pictographs", cbTS.candidateList[candCursor])
                        elif cbTS.emojitype == 2:
                            if cbTS.compositionBufferMode:
                                cbTS.compositionBufferMenuItem = "miscellaneous," + cbTS.candidateList[candCursor]
                            cbTS.menucandidates = self.emoji.getCharDef("miscellaneous", cbTS.candidateList[candCursor])
                        elif cbTS.emojitype == 3:
                            if cbTS.compositionBufferMode:
                                cbTS.compositionBufferMenuItem = "dingbats," + cbTS.candidateList[candCursor]
                            cbTS.menucandidates = self.emoji.getCharDef("dingbats", cbTS.candidateList[candCursor])
                        elif cbTS.emojitype == 4:
                            if cbTS.compositionBufferMode:
                                cbTS.compositionBufferMenuItem = "transport," + cbTS.candidateList[candCursor]
                            cbTS.menucandidates = self.emoji.getCharDef("transport", cbTS.candidateList[candCursor])
                        cbTS.resetMenuCand = self.switchMenuType(cbTS, 9)
                    elif cbTS.menutype == 9: # 執行表情符號分類子頁面項目
                        if cbTS.compositionBufferMode:
                            self.removeCompositionBufferString(cbTS, len(cbTS.compositionChar), True)
                            self.setCompositionBufferString(cbTS, cbTS.candidateList[candCursor], 0)
                            cbTS.compositionBufferType = "menuemoji"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionBufferMenuItem, cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(cbTS.candidateList[candCursor])
                        cbTS.resetMenuCand = self.closeMenuCand(cbTS)

                if cbTS.resetMenuCand and cbTS.showmenu:
                    view.replace(cbTS.menucandidates)

                # 更新選字視窗游標位置
                candCursor = view.cursor
                cbTS.setCandidateCursor(candCursor)
                cbTS.setCandidateList(list(view.page_items))

        # 按鍵處理 ----------------------------------------------------------------
        # 某些狀況須要特別處理或忽略
        # 如果輸入編輯區為空且選單未開啟過，不處理 Enter 及 Backspace 鍵
        if not cbTS.isComposing() and cbTS.closemenu and not cbTS.multifunctionmode:
            if keyCode == VK_RETURN or keyCode == VK_BACK:
                return False

        # 若按下 Shift 鍵,且沒有按下其它的按鍵
        if keyEvent.isKeyDown(VK_SHIFT) and not keyEvent.isPrintableChar():
            return False

        # 若按下 Ctrl 鍵 (issue #826：enableCtrlSymbols 可關閉擷取)
        if cbTS.langMode == CHINESE_MODE and keyEvent.isKeyDown(VK_CONTROL) and cbTS.enableCtrlSymbols:
            # 若按下的是指定的符號鍵，輸入法需要處理此按鍵
            if self.isCtrlSymbolsChar(keyCode):
                if cbTS.msymbols.isInCharDef(charStr) and cbTS.closemenu and not cbTS.multifunctionmode:
                    if cbTS.homophoneQuery and cbTS.homophonemode:
                        self.resetHomophoneMode(cbTS)

                    if not cbTS.compositionBufferMode:
                        if not cbTS.ctrlsymbolsmode:
                            cbTS.ctrlsymbolsmode = True
                            cbTS.compositionChar = charStr
                        elif cbTS.msymbols.isInCharDef(cbTS.compositionChar + charStr):
                            cbTS.compositionChar += charStr
                        elif cbTS.ctrlsymbolsmode and cbTS.compositionChar != '':
                            commitStr = cbTS.compositionString
                            self.resetComposition(cbTS)

                            if cbTS.directOutMSymbols:
                                cbTS.setCommitString(commitStr)
                                cbTS.keepComposition = True
                                cbTS.keepType = "ctrlsymbols"
                                cbTS.ctrlsymbolsmode = True

                            cbTS.compositionChar = charStr
                        candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                        cbTS.setCompositionString(candidates[0])
                    else:
                        if not cbTS.ctrlsymbolsmode and cbTS.compositionChar == '':
                            cbTS.ctrlsymbolsmode = True
                            cbTS.compositionChar = charStr
                            candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                            self.setCompositionBufferString(cbTS, candidates[0], 0)
                        elif cbTS.msymbols.isInCharDef(cbTS.compositionChar + charStr):
                            candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                            self.removeCompositionBufferString(cbTS, len(candidates[0]), True)
                            cbTS.compositionChar += charStr
                            candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                            self.setCompositionBufferString(cbTS, candidates[0], 0)
                        elif cbTS.ctrlsymbolsmode and cbTS.compositionChar != '':
                            RemoveStringLength = self.calcRemoveStringLength(cbTS) if cbTS.directShowCand and not cbTS.directOutMSymbols else 0
                            cbTS.compositionBufferType = "msymbols"
                            commitStrList = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                            commitStr = ""
                            if cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in commitStrList:
                                commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                            elif cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in commitStrList:
                                commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                            strLength = len(commitStr)
                            if strLength >= 1:
                                for cStr in commitStr:
                                    strLength -= 1
                                    cChar = cbTS.compositionChar[commitStr.index(cStr)]
                                    self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cChar, cbTS.compositionBufferCursor - strLength)
                            cbTS.compositionChar = charStr
                            candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                            self.setCompositionBufferString(cbTS, candidates[0], RemoveStringLength)
                    if cbTS.imeDirName == "chedayi":
                        if charStr in "'[]-\\":
                            cbTS.canUseSelKey = False

        if cbTS.ctrlsymbolsmode and keyCode == VK_RETURN and cbTS.isComposing() and not cbTS.showCandidates:
            cbTS.setCommitString(cbTS.compositionString)
            self.resetComposition(cbTS)
            self.resetCompositionBuffer(cbTS)

        if cbTS.ctrlsymbolsmode and cbTS.directCommitSymbol and not keyEvent.isKeyDown(VK_CONTROL) and keyEvent.isPrintableChar():
            if not cbTS.msymbols.isInCharDef(cbTS.compositionChar + charStr) and cbTS.cin.isInKeyName(charStrLow):
                if not cbTS.compositionBufferMode:
                    cbTS.setCommitString(cbTS.compositionString)
                    self.resetComposition(cbTS)
                    cbTS.keepComposition = True
                else:
                    cbTS.compositionBufferType = "msymbols"
                    commitStrList = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                    commitStr = ""
                    if cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in commitStrList:
                        commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                    elif cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1] in commitStrList:
                        commitStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                    strLength = len(commitStr)
                    if strLength >= 1:
                        for cStr in commitStr:
                            strLength -= 1
                            cChar = cbTS.compositionChar[commitStr.index(cStr)]
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cChar, cbTS.compositionBufferCursor - strLength)
                    self.resetComposition(cbTS)
                cbTS.ctrlsymbolsmode = False

        # 大易須換回選字鍵
        if not cbTS.showmenu:
            if cbTS.imeDirName == "chedayi":
                cbTS.selKeys = "'[]-\\"
                if not self.candselKeys == "0'[]-\\":
                    self.candselKeys = "0'[]-\\"
                    cbTS.TextService.setSelKeys(cbTS, self.candselKeys)
                    cbTS.isSelKeysChanged = True

        # 按下的鍵為 CIN 內有定義的字根
        if cbTS.cin.isInKeyName(charStrLow) and cbTS.closemenu and not cbTS.multifunctionmode and not keyEvent.isKeyDown(VK_CONTROL) and not cbTS.ctrlsymbolsmode and not cbTS.dayisymbolsmode and not cbTS.selcandmode and not cbTS.tempEnglishMode and not cbTS.phrasemode:
            # 若按下 Shift 鍵
            if keyEvent.isKeyDown(VK_SHIFT) and cbTS.langMode == CHINESE_MODE and not cbTS.imeDirName == "cheez":
                CommitStr = charStr
                # 如果按鍵及萬用字元為*
                if charStr == '*' and cbTS.supportWildcard and cbTS.selWildcardChar == charStr: 
                    keyname = '＊'
                    if cbTS.compositionBufferMode:
                        if (len(cbTS.compositionChar) < cbTS.maxCharLength):
                            cbTS.compositionChar += '*'
                            self.setCompositionBufferString(cbTS, keyname, 0)
                    else:
                        cbTS.compositionChar += '*'
                        cbTS.setCompositionString(cbTS.compositionString + keyname)
                # Shift + 字母直接切換成英文模式(issue #890，與新酷音 shiftLetterSwitchToEnglish 同設定)
                # 優先於快速輸入符號；要切回中文模式，單按 Shift 即可(switchLangWithShift)
                elif (cbTS.shiftLetterSwitchToEnglish and self.isLetterChar(keyCode)
                        and not cbTS.isComposing() and not cbTS.showCandidates):
                    CommitStr = (self.charCodeToFullshape(cbTS, charCode, keyCode)
                                 if cbTS.shapeMode == FULLSHAPE_MODE else charStr)
                    if cbTS.outputSmallLetterWithShift:
                        CommitStr = charStr.upper() if cbTS.capsStates else charStr.lower()
                    cbTS.langMode = ENGLISH_MODE
                    self.updateLangButtons(cbTS)
                    if cbTS.compositionBufferMode:
                        RemoveStringLength = 0
                        if not cbTS.compositionChar == '':
                            RemoveStringLength = self.calcRemoveStringLength(cbTS)
                        self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                        cbTS.compositionBufferType = "english"
                        self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                    else:
                        cbTS.setCommitString(CommitStr)
                    self.resetComposition(cbTS)
                # 使用 Shift 鍵做全形輸入 (easy symbol input)
                # 這裡的 easy symbol input，是定義在 swkb.dat 設定檔中的符號
                elif cbTS.easySymbolsWithShift and self.isLetterChar(keyCode):
                    if cbTS.swkb.isInCharDef(charStr.upper()):
                        candidates = cbTS.swkb.getCharDef(charStr.upper())
                        CommitStr = candidates[0]
                        candidates = []
                    else: # 不在快速符號表裡
                        if cbTS.shapeMode == FULLSHAPE_MODE: # 全形模式
                            CommitStr = self.charCodeToFullshape(cbTS, charCode, keyCode)
                        else:
                            if cbTS.outputSmallLetterWithShift:
                                CommitStr = charStr.upper() if cbTS.capsStates else charStr.lower()
                    if cbTS.compositionBufferMode:
                        RemoveStringLength = 0
                        if not cbTS.compositionChar == '':
                            RemoveStringLength = self.calcRemoveStringLength(cbTS)
                        self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)

                        if cbTS.swkb.isInCharDef(charStr.upper()):
                            cbTS.compositionBufferType = "swkb"
                            for char in CommitStr:
                                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor - CommitStr.index(char))
                        else:
                            cbTS.compositionBufferType = "fullshape" if cbTS.shapeMode == FULLSHAPE_MODE else "english"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                    else:
                        cbTS.setCommitString(CommitStr)
                    self.resetComposition(cbTS)
                # 如果啟用 Shift 輸入全形標點
                elif cbTS.fullShapeSymbols:
                    # 如果是符號或數字，將字串轉為全形再輸出
                    if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                        if cbTS.fsymbols.isInCharDef(charStr):
                            self.setOutputFSymbols(cbTS, charStr)
                        else:
                            if cbTS.cin.isInKeyName(charStrLow): # 如果是 CIN 所定義的字根
                                RemoveStringLength = 0
                                if cbTS.compositionBufferMode:
                                    if not cbTS.compositionChar == '':
                                        RemoveStringLength = self.calcRemoveStringLength(cbTS)

                                cbTS.compositionChar = charStrLow
                                keyname = cbTS.cin.getKeyName(charStrLow)

                                if cbTS.compositionBufferMode:
                                    self.setCompositionBufferString(cbTS, keyname, RemoveStringLength)
                                    if not cbTS.directShowCand:
                                        self.resetComposition(cbTS)
                                else:
                                    cbTS.setCompositionString(keyname)
                                    cbTS.setCompositionCursor(len(cbTS.compositionString))
                            else:
                                if cbTS.shapeMode == FULLSHAPE_MODE: # 全形模式
                                    CommitStr = self.SymbolscharCodeToFullshape(charCode)
                                if cbTS.compositionBufferMode:
                                    RemoveStringLength = 0
                                    if not cbTS.compositionChar == '':
                                        RemoveStringLength = self.calcRemoveStringLength(cbTS)
                                    self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                                    cbTS.compositionBufferType = "fullshape"
                                    self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                                else:
                                    cbTS.setCommitString(CommitStr)
                                self.resetComposition(cbTS)
                    else: #如果是字母
                        if cbTS.shapeMode == FULLSHAPE_MODE: # 全形模式
                            CommitStr = self.charCodeToFullshape(cbTS, charCode, keyCode)
                        else:
                            if cbTS.outputSmallLetterWithShift:
                                CommitStr = charStr.upper() if cbTS.capsStates else charStr.lower()
                        if cbTS.compositionBufferMode:
                            RemoveStringLength = 0
                            if not cbTS.compositionChar == '':
                                RemoveStringLength = self.calcRemoveStringLength(cbTS)
                            self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                            cbTS.compositionBufferType = "fullshape" if cbTS.shapeMode == FULLSHAPE_MODE else "english"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(CommitStr)
                        self.resetComposition(cbTS)
                else: # 如果未使用 SHIFT 輸入快速符號或全形標點
                    if cbTS.cin.isInKeyName(charStrLow) and (self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode)): # 如果是 CIN 所定義的字根
                        cbTS.compositionChar = charStrLow
                        keyname = cbTS.cin.getKeyName(charStrLow)
                        if cbTS.compositionBufferMode:
                            self.setCompositionBufferString(cbTS, keyname, 0)
                        else:
                            cbTS.setCompositionString(keyname)
                            cbTS.setCompositionCursor(len(cbTS.compositionString))
                    else:
                        if cbTS.shapeMode == FULLSHAPE_MODE: # 全形模式
                            # 如果是符號或數字，將字串轉為全形再輸出
                            if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                                CommitStr = self.SymbolscharCodeToFullshape(charCode)
                            else:
                                CommitStr = self.charCodeToFullshape(cbTS, charCode, keyCode)
                        else:
                            if self.isLetterChar(keyCode) and cbTS.outputSmallLetterWithShift:
                                CommitStr = charStr.upper() if cbTS.capsStates else charStr.lower()
                        if cbTS.compositionBufferMode and cbTS.isComposing():
                            RemoveStringLength = 0
                            if not cbTS.compositionChar == '':
                                RemoveStringLength = self.calcRemoveStringLength(cbTS)
                            self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                            cbTS.compositionBufferType = "fullshape" if cbTS.shapeMode == FULLSHAPE_MODE else "english"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(CommitStr)
                        self.resetComposition(cbTS)
            else: # 若沒按下 Shift 鍵
                # 如果是英文全形模式，將字串轉為全形再輸出
                if cbTS.shapeMode == FULLSHAPE_MODE and cbTS.langMode == ENGLISH_MODE:
                    # 如果是符號或數字，將字串轉為全形再輸出
                    if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                        CommitStr = self.SymbolscharCodeToFullshape(charCode)
                    else:
                        CommitStr = self.charCodeToFullshape(cbTS, charCode, keyCode)
                    cbTS.setCommitString(CommitStr)
                    if cbTS.compositionBufferMode:
                        self.resetCompositionBuffer(cbTS)
                    self.resetComposition(cbTS)
                else: # 送出 CIN 所定義的字根
                    if not cbTS.directShowCand and cbTS.showCandidates and self.isInSelKeys(cbTS, charCode):
                        # 不送出 CIN 所定義的字根
                        cbTS.compositionChar = cbTS.compositionChar
                    elif self.usesPlainSelKeys(cbTS) and cbTS.showCandidates and self.isInSelKeys(cbTS, charCode):
                        # 不送出 CIN 所定義的字根
                        cbTS.compositionChar = cbTS.compositionChar
                    else:
                        # 如果是注音輸入法
                        if cbTS.imeDirName == "chephonetic":
                            if not cbTS.keyboardLayout == 0 and not chr(charCode).lower() in cbTS.kbtypelist[cbTS.keyboardLayout]:
                                cbTS.compositionChar = cbTS.compositionChar
                            else:
                                if len(cbTS.compositionChar) > 0:
                                    cbTS.updateCompositionChar(charStrLow)
                                else:
                                    cbTS.compositionChar += charStrLow
                                    keyname = cbTS.cin.getKeyName(charStrLow)
                                    if cbTS.compositionBufferMode:
                                        self.setCompositionBufferString(cbTS, keyname, 0)
                                    else:
                                        cbTS.setCompositionString(cbTS.compositionString + keyname)
                                        cbTS.setCompositionCursor(len(cbTS.compositionString))
                        else:
                            if not cbTS.menusymbolsmode:
                                cbTS.compositionChar += charStrLow
                                keyname = cbTS.cin.getKeyName(charStrLow)

                                if cbTS.compositionBufferMode:
                                    if (len(cbTS.compositionChar) <= cbTS.maxCharLength):
                                        self.setCompositionBufferString(cbTS, keyname, 0)
                                    else:
                                        cbTS.compositionChar = cbTS.compositionChar[:-1]
                                else:
                                    cbTS.setCompositionString(cbTS.compositionString + keyname)
                                    cbTS.setCompositionCursor(len(cbTS.compositionString))
                            else:
                                cbTS.menusymbolsmode = False
        # 按下的鍵不存在於 CIN 所定義的字根
        elif not cbTS.cin.isInKeyName(charStrLow) and cbTS.closemenu and not cbTS.multifunctionmode and not keyEvent.isKeyDown(VK_CONTROL) and not cbTS.ctrlsymbolsmode and not cbTS.dayisymbolsmode and not cbTS.selcandmode and not cbTS.tempEnglishMode and not cbTS.phrasemode:
            # 若按下 Shift 鍵
            if keyEvent.isKeyDown(VK_SHIFT) and cbTS.langMode == CHINESE_MODE:
                # 如果按鍵及萬用字元為*
                if charStr == '*' and cbTS.supportWildcard and cbTS.selWildcardChar == charStr: 
                    keyname = '＊'
                    if cbTS.compositionBufferMode:
                        if (len(cbTS.compositionChar) < cbTS.maxCharLength):
                            cbTS.compositionChar += '*'
                            self.setCompositionBufferString(cbTS, keyname, 0)
                    else:
                        cbTS.compositionChar += '*'
                        cbTS.setCompositionString(cbTS.compositionString + keyname)
                # Shift + 字母直接切換成英文模式(issue #890，與新酷音 shiftLetterSwitchToEnglish 同設定)
                # 按下的鍵不在 CIN 字根表時也要切換，優先於全形標點
                elif (cbTS.shiftLetterSwitchToEnglish and self.isLetterChar(keyCode)
                        and not cbTS.isComposing() and not cbTS.showCandidates):
                    CommitStr = (self.charCodeToFullshape(cbTS, charCode, keyCode)
                                 if cbTS.shapeMode == FULLSHAPE_MODE else charStr)
                    if cbTS.outputSmallLetterWithShift:
                        CommitStr = charStr.upper() if cbTS.capsStates else charStr.lower()
                    cbTS.langMode = ENGLISH_MODE
                    self.updateLangButtons(cbTS)
                    if cbTS.compositionBufferMode:
                        RemoveStringLength = 0
                        if not cbTS.compositionChar == '':
                            RemoveStringLength = self.calcRemoveStringLength(cbTS)
                        self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                        cbTS.compositionBufferType = "english"
                        self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                    else:
                        cbTS.setCommitString(CommitStr)
                    self.resetComposition(cbTS)
                # 如果停用 Shift 輸入全形標點
                elif not cbTS.fullShapeSymbols:
                    # 如果是全形模式，將字串轉為全形再輸出
                    if cbTS.shapeMode == FULLSHAPE_MODE:
                        # 如果是符號或數字，將字串轉為全形再輸出
                        if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                            CommitStr = self.SymbolscharCodeToFullshape(charCode)
                        else:
                            CommitStr = self.charCodeToFullshape(cbTS, charCode, keyCode)
                        if cbTS.compositionBufferMode:
                            RemoveStringLength = 0
                            if not cbTS.compositionChar == '':
                                RemoveStringLength = self.calcRemoveStringLength(cbTS)
                            self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                            cbTS.compositionBufferType = "fullshape"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(CommitStr)
                        self.resetComposition(cbTS)
                    else: # 半形模式直接輸出不作處理
                        CommitStr = charStr
                        if self.isLetterChar(keyCode) and cbTS.outputSmallLetterWithShift:
                            CommitStr = charStr.upper() if cbTS.capsStates else charStr.lower()
                        if cbTS.compositionBufferMode:
                            RemoveStringLength = 0
                            if not cbTS.compositionChar == '':
                                RemoveStringLength = self.calcRemoveStringLength(cbTS)
                            self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                            cbTS.compositionBufferType = "english"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                        else:
                            cbTS.setCommitString(CommitStr)
                        self.resetComposition(cbTS)
                else: # 如果啟用 Shift 輸入全形標點
                    # 如果是符號或數字鍵，將字串轉為全形再輸出
                    if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                        # 如果該鍵有定義在 fsymbols
                        if cbTS.fsymbols.isInCharDef(charStr):
                            self.setOutputFSymbols(cbTS, charStr)
                        else: # 沒有定義在 fsymbols 裡
                            if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                                CommitStr = self.SymbolscharCodeToFullshape(charCode)
                            else:
                                CommitStr = self.charCodeToFullshape(cbTS, charCode, keyCode)
                            if cbTS.compositionBufferMode:
                                RemoveStringLength = 0
                                if not cbTS.compositionChar == '':
                                    RemoveStringLength = self.calcRemoveStringLength(cbTS)
                                self.setCompositionBufferString(cbTS, CommitStr, RemoveStringLength)
                                cbTS.compositionBufferType = "fullshape"
                                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                            else:
                                cbTS.setCommitString(CommitStr)
                            self.resetComposition(cbTS)
            else: # 若沒按下 Shift 鍵
                # 如果是全形模式，將字串轉為全形再輸出
                if cbTS.shapeMode == FULLSHAPE_MODE and len(cbTS.compositionChar) == 0:
                    if keyEvent.isPrintableChar():
                        if not(cbTS.phrasemode and (self.isNumberChar(keyCode) or keyCode == VK_SPACE)):
                            if self.isSymbolsChar(keyCode) or self.isNumberChar(keyCode):
                                CommitStr = self.SymbolscharCodeToFullshape(charCode)
                            else:
                                CommitStr = self.charCodeToFullshape(cbTS, charCode, keyCode)

                            if not cbTS.compositionBufferMode:
                                cbTS.setCommitString(CommitStr)
                                self.resetComposition(cbTS)
                            else:
                                # 如果是英文全形模式，將字串轉為全形再輸出
                                if cbTS.langMode == ENGLISH_MODE:
                                    cbTS.setCommitString(CommitStr)
                                    self.resetCompositionBuffer(cbTS)
                                else:
                                    self.setCompositionBufferString(cbTS, CommitStr, 0)
                                    cbTS.compositionBufferType = "fullshape"
                                    self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                                self.resetComposition(cbTS)
                else: # 半形模式
                    if cbTS.compositionBufferMode:
                        if cbTS.isComposing() and keyEvent.isPrintableChar() and not cbTS.showCandidates and cbTS.compositionChar == '':
                            self.setCompositionBufferString(cbTS, charStr, 0)
                            cbTS.compositionBufferType = "english"
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, charStr, cbTS.compositionBufferCursor)
                            self.resetComposition(cbTS)

        if cbTS.langMode == CHINESE_MODE and len(cbTS.compositionChar) >= 1 and not cbTS.menumode and not cbTS.multifunctionmode:
            cbTS.showmenu = False
            if not cbTS.directShowCand and not cbTS.selcandmode:
                if not cbTS.lastCompositionCharLength == len(cbTS.compositionChar):
                    cbTS.lastCompositionCharLength = len(cbTS.compositionChar)
                    cbTS.isShowCandidates = False
                    cbTS.setShowCandidates(False)

            # 按下 ESC 鍵
            if keyCode == VK_ESCAPE and (cbTS.showCandidates or len(cbTS.compositionChar) > 0):
                cbTS.lastCompositionCharLength = 0
                if not cbTS.directShowCand:
                    cbTS.isShowCandidates = False
                if cbTS.compositionBufferMode:
                    if cbTS.compositionChar != "":
                        if not cbTS.selcandmode:
                            keyLength = self.calcRemoveStringLength(cbTS)
                            self.removeCompositionBufferString(cbTS, keyLength, True)
                        self.resetComposition(cbTS)
                        cbTS.keyUsedState = True
                else:
                    self.resetComposition(cbTS)

            # 刪掉一個字根
            if keyCode == VK_BACK:
                if cbTS.homophoneQuery and cbTS.homophonemode:
                    self.resetHomophoneMode(cbTS)

                if not cbTS.compositionBufferMode:
                    if cbTS.compositionString != "":
                        if cbTS.cin.isInKeyName(cbTS.compositionChar[len(cbTS.compositionChar)-1:]):
                            keyLength = len(cbTS.cin.getKeyName(cbTS.compositionChar[len(cbTS.compositionChar)-1:]))
                        else:
                            keyLength = 1
                        cbTS.setCompositionString(cbTS.compositionString[:-keyLength])
                        cbTS.keyUsedState = True
                else:
                    if cbTS.compositionBufferString != "" and cbTS.compositionChar != "":
                        if not cbTS.selcandmode:
                            if cbTS.cin.isInKeyName(cbTS.compositionChar[len(cbTS.compositionChar)-1:]):
                                keyLength = len(cbTS.cin.getKeyName(cbTS.compositionChar[len(cbTS.compositionChar)-1:]))
                            else:
                                keyLength = 1
                            self.removeCompositionBufferString(cbTS, keyLength, True)
                            cbTS.keyUsedState = True

                if cbTS.keyUsedState:
                    cbTS.compositionChar = cbTS.compositionChar[:-1]
                    cbTS.lastCompositionCharLength = cbTS.lastCompositionCharLength - 1
                    cbTS.setCandidateCursor(0)
                    cbTS.candidateView.reset_position()
                    cbTS.wildcardQuery.clear()
                    if not cbTS.directShowCand:
                        cbTS.isShowCandidates = False
                        cbTS.setShowCandidates(False)
                    if cbTS.compositionChar == '':
                        self.resetComposition(cbTS)

            # 組字字根超過最大值
            if len(cbTS.compositionChar) > cbTS.maxCharLength:
                if cbTS.cin.isInKeyName(cbTS.compositionChar[len(cbTS.compositionChar)-1:]):
                    keyLength = len(cbTS.cin.getKeyName(cbTS.compositionChar[len(cbTS.compositionChar)-1:]))
                else:
                    keyLength = 1
                if cbTS.compositionBufferMode:
                    self.removeCompositionBufferString(cbTS, keyLength, False)
                else:
                    cbTS.setCompositionString(cbTS.compositionString[:-keyLength])
                cbTS.compositionChar = cbTS.compositionChar[:-1]

            if cbTS.homophoneQuery and cbTS.homophonemode and cbTS.homophoneChar == cbTS.compositionChar:
                candidates = cbTS.homophonecandidates
            elif cbTS.cin.isInCharDef(cbTS.compositionChar) and cbTS.closemenu and not cbTS.ctrlsymbolsmode and not cbTS.dayisymbolsmode:
                candidates = cbTS.cin.getCharDef(cbTS.compositionChar)
                if cbTS.sortByPhrase and candidates:
                    candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar, candidates)
                if cbTS.compositionBufferMode and not cbTS.selcandmode:
                    cbTS.compositionBufferType = "default"
            elif cbTS.imeDirName == "chepinyin" and cbTS.cinFileList[cbTS.cfg.selCinType] == "thpinyin.json" and not cbTS.ctrlsymbolsmode:
                if cbTS.cin.isInCharDef(cbTS.compositionChar + "1") and cbTS.closemenu and not cbTS.ctrlsymbolsmode:
                    candidates = cbTS.cin.getCharDef(cbTS.compositionChar + '1')
                    if cbTS.sortByPhrase and candidates:
                        candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                    candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar + "1", candidates)
                    if cbTS.compositionBufferMode and not cbTS.selcandmode:
                        cbTS.compositionBufferType = "default"
            elif cbTS.fullShapeSymbols and cbTS.fsymbols.isInCharDef(cbTS.compositionChar) and cbTS.closemenu:
                candidates = cbTS.fsymbols.getCharDef(cbTS.compositionChar)
                if cbTS.compositionBufferMode and not cbTS.selcandmode:
                    cbTS.compositionBufferType = "fsymbols"
            elif cbTS.msymbols.isInCharDef(cbTS.compositionChar) and cbTS.closemenu and cbTS.ctrlsymbolsmode:
                candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                if cbTS.compositionBufferMode and not cbTS.selcandmode:
                    cbTS.compositionBufferType = "msymbols"
            elif cbTS.dayisymbolsmode and cbTS.closemenu:
                if cbTS.dsymbols.isInCharDef(cbTS.compositionChar[1:]):
                    candidates = cbTS.dsymbols.getCharDef(cbTS.compositionChar[1:])
                    if cbTS.compositionBufferMode and not cbTS.selcandmode:
                        self.setCompositionBufferString(cbTS, candidates[0], 1)
                        cbTS.compositionBufferType = "dayisymbols"
                    else:
                        cbTS.setCompositionString(candidates[0])
            elif cbTS.supportWildcard and cbTS.selWildcardChar in cbTS.compositionChar and cbTS.closemenu:
                fallback = None
                if cbTS.imeDirName == "chepinyin" and cbTS.cinFileList[cbTS.cfg.selCinType] == "thpinyin.json":
                    fallback = cbTS.compositionChar + "1"
                if not cbTS.wildcardQuery.cached_for(
                        cbTS.cin, cbTS.compositionChar, cbTS.selWildcardChar,
                        cbTS.candMaxItems, fallback):
                    cbTS.setCandidateCursor(0)
                    cbTS.candidateView.reset_position()
                candidates = cbTS.wildcardQuery.query(
                    cbTS.cin, cbTS.compositionChar, cbTS.selWildcardChar,
                    cbTS.candMaxItems, fallback)
                if cbTS.compositionBufferMode and not cbTS.selcandmode:
                    cbTS.compositionBufferType = "default"
                if cbTS.sortByPhrase and candidates:
                    candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar, candidates)

        # 組字編輯模式
        if cbTS.compositionBufferMode and cbTS.isComposing() and cbTS.compositionChar == "" and cbTS.closemenu and not cbTS.multifunctionmode and not cbTS.phrasemode and not cbTS.selcandmode:
            changelastCommitString = False
            if keyCode == VK_LEFT:
                if cbTS.compositionBufferCursor > 0:
                    cbTS.compositionBufferCursor -= 1
                    cbTS.setCompositionCursor(cbTS.compositionBufferCursor)
                    changelastCommitString = True
            elif keyCode == VK_RIGHT:
                if cbTS.compositionBufferCursor < len(cbTS.compositionBufferString):
                    cbTS.compositionBufferCursor += 1
                    cbTS.setCompositionCursor(cbTS.compositionBufferCursor)
                    changelastCommitString = True
            elif keyCode == VK_HOME:
                cbTS.compositionBufferCursor = 0
                cbTS.setCompositionCursor(cbTS.compositionBufferCursor)
                changelastCommitString = True
            elif keyCode == VK_END:
                cbTS.compositionBufferCursor = len(cbTS.compositionBufferString)
                cbTS.setCompositionCursor(cbTS.compositionBufferCursor)
                changelastCommitString = True
            elif keyCode == VK_BACK:
                if cbTS.compositionBufferCursor != 0 and cbTS.compositionBufferString != "" and not cbTS.keyUsedState:
                    if cbTS.compositionBufferCursor - 1 in cbTS.compositionBufferChar:
                        del cbTS.compositionBufferChar[cbTS.compositionBufferCursor - 1]
                    for key in cbTS.compositionBufferChar:
                        if key > cbTS.compositionBufferCursor - 1:
                            cbTS.compositionBufferChar[key - 1] = cbTS.compositionBufferChar.pop(key)
                    self.removeCompositionBufferString(cbTS, 1, True)
                    changelastCommitString = True
                if cbTS.compositionBufferString == '':
                    cbTS.compositionBufferChar = {}
                    self.resetComposition(cbTS)
                    self.resetCompositionBuffer(cbTS)
                    cbTS.tempEnglishMode = False
            elif keyCode == VK_DELETE:
                if cbTS.compositionBufferCursor != len(cbTS.compositionBufferString) and cbTS.compositionBufferString != "":
                    if cbTS.compositionBufferCursor in cbTS.compositionBufferChar:
                        del cbTS.compositionBufferChar[cbTS.compositionBufferCursor]
                    for key in cbTS.compositionBufferChar:
                        if key > cbTS.compositionBufferCursor:
                            cbTS.compositionBufferChar[key - 1] = cbTS.compositionBufferChar.pop(key)
                    self.removeCompositionBufferString(cbTS, 1, False)
                    changelastCommitString = True
                if cbTS.compositionBufferString == '':
                    cbTS.compositionBufferChar = {}
                    self.resetComposition(cbTS)
                    self.resetCompositionBuffer(cbTS)
                    cbTS.tempEnglishMode = False
            elif keyCode == VK_ESCAPE and not cbTS.keyUsedState:
                self.resetComposition(cbTS)
                self.resetCompositionBuffer(cbTS)
                cbTS.compositionBufferChar = {}
                cbTS.tempEnglishMode = False
            elif keyCode == VK_RETURN:
                cbTS.setCommitString(cbTS.compositionBufferString)
                self.resetComposition(cbTS)
                self.resetCompositionBuffer(cbTS)
                cbTS.compositionBufferChar = {}
                cbTS.tempEnglishMode = False
            elif keyCode == VK_DOWN:
                cbTS.tempengcandidates = []
                selStringPos = cbTS.compositionBufferCursor if cbTS.compositionBufferCursor <= len(cbTS.compositionBufferString) - 1 else cbTS.compositionBufferCursor - 1

                if selStringPos in cbTS.compositionBufferChar:
                    sellist = cbTS.compositionBufferChar[selStringPos]
                    if sellist[0] == 'msymbols':
                        cbTS.compositionChar = sellist[1] if sellist[1][0] != cbTS.leadInKey else sellist[1][1:]
                        candidates = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                        cbTS.selcandmode = True
                    elif sellist[0] == 'dayisymbols':
                        cbTS.compositionChar = sellist[1]
                        candidates = cbTS.dsymbols.getCharDef(sellist[1][1:])
                        cbTS.selcandmode = True
                    elif sellist[0] == 'fsymbols':
                        cbTS.compositionChar = 'none'
                        candidates = cbTS.fsymbols.getCharDef(sellist[1])
                        cbTS.selcandmode = True
                    elif sellist[0] == 'menusymbols':
                        cbTS.compositionChar = 'none'
                        candidates = cbTS.symbols.getCharDef(sellist[1])
                        cbTS.selcandmode = True
                    elif sellist[0] == 'menubopomofo':
                        cbTS.compositionChar = 'none'
                        candidates = cbTS.bopomofolist
                        cbTS.selcandmode = True
                    elif sellist[0] == 'menuflangs':
                        cbTS.compositionChar = 'none'
                        candidates = cbTS.flangs.getCharDef(sellist[1])
                        cbTS.selcandmode = True
                    elif sellist[0] == 'menuemoji':
                        cbTS.compositionChar = 'none'
                        elist = sellist[1].split(',', 2)
                        candidates = self.emoji.getCharDef(elist[0], elist[1])
                        cbTS.selcandmode = True
                    elif sellist[0] == 'default':
                        if cbTS.cin.isInCharDef(sellist[1]):
                            cbTS.compositionChar = sellist[1]
                            candidates = cbTS.cin.getCharDef(sellist[1])
                            if cbTS.sortByPhrase and candidates:
                                candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                            candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar, candidates)
                            cbTS.selcandmode = True
                    else:
                        if cbTS.cin.isHaveKey(cbTS.compositionBufferString[cbTS.compositionBufferCursor]):
                            cbTS.compositionChar = cbTS.cin.getKey(cbTS.compositionBufferString[cbTS.compositionBufferCursor])
                            candidates = cbTS.cin.getCharDef(cbTS.compositionChar)
                            if cbTS.sortByPhrase and candidates:
                                candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                            candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar, candidates)
                            cbTS.selcandmode = True
                        else:
                            cbTS.selcandmode = False
                            if not cbTS.client.isUiLess:
                                cbTS.isShowMessage = True
                                cbTS.showMessage("沒有候選字...", cbTS.messageDurationTime)

                    if cbTS.selcandmode:
                        cbTS.isShowCandidates = True
                        cbTS.canSetCommitString = False
                        cbTS.tempengcandidates = copy.deepcopy(candidates)

            if changelastCommitString and cbTS.compositionBufferString != '':
                if cbTS.compositionBufferCursor > 0:
                    cbTS.lastCommitString = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]

        if cbTS.selcandmode and cbTS.compositionChar != '':
            candidates = cbTS.tempengcandidates

        # 候選清單處理
        if (cbTS.langMode == CHINESE_MODE and len(cbTS.compositionChar) >= 1 and not cbTS.menumode) or (cbTS.tempEnglishMode and cbTS.isComposing()):
            # 如果字根首字是符號就直接輸出
            if cbTS.directCommitSymbol and not cbTS.tempEnglishMode and not cbTS.phrasemode and not cbTS.selcandmode:
                # 如果是全形標點
                if cbTS.fullShapeSymbols and cbTS.fullsymbolsmode:
                    if len(cbTS.compositionChar) >= 2 and cbTS.fsymbols.isInCharDef(cbTS.compositionChar[0]):
                        cbTS.fullsymbolsmode = False
                        if not cbTS.cin.isInCharDef(cbTS.compositionChar):
                            if cbTS.compositionBufferMode:
                                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar[0], cbTS.compositionBufferCursor - 1)
                                cbTS.compositionChar = cbTS.compositionChar[1:]
                            else:
                                cbTS.keepComposition = True
                                commitStr = cbTS.compositionString[:1]
                                compositionStr = cbTS.compositionString[1:]
                                compositionChar = cbTS.compositionChar[1:]
                                cbTS.setCommitString(commitStr)
                                cbTS.compositionChar = compositionChar
                                cbTS.setCompositionString(compositionStr)
                                cbTS.setCompositionCursor(len(cbTS.compositionString))
                            if cbTS.cin.isInCharDef(cbTS.compositionChar):
                                candidates = cbTS.cin.getCharDef(cbTS.compositionChar)
                                if cbTS.sortByPhrase and candidates:
                                    candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                                candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar, candidates)
                # 如果是碼表標點
                if cbTS.cin.isInKeyName(cbTS.compositionChar[0]):
                    if cbTS.cin.getKeyName(cbTS.compositionChar[0]) in cbTS.directCommitSymbolList:
                        if not cbTS.cin.isInCharDef(cbTS.compositionChar):
                            if cbTS.compositionBufferMode:
                                cursorPos = cbTS.compositionBufferCursor
                                if cbTS.cin.isInCharDef(cbTS.compositionChar[:-1]):
                                    cursorPos = cbTS.compositionBufferCursor - len(cbTS.compositionChar[:-1])
                                cbTS.compositionBufferType = "default"
                                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar[0], cursorPos)
                                cbTS.compositionChar = cbTS.compositionChar[1:]
                            else:
                                if len(cbTS.compositionChar) >= 2 and not cbTS.cin.getKeyName(cbTS.compositionChar[1]) in cbTS.directCommitSymbolList:
                                    cbTS.keepComposition = True
                                    commitStr = cbTS.cin.getKeyName(cbTS.compositionChar[:1])
                                    compositionStr = cbTS.compositionString[1:]
                                    compositionChar = cbTS.compositionChar[1:]
                                    cbTS.setCommitString(commitStr)
                                    cbTS.compositionChar = compositionChar
                                    cbTS.setCompositionString(compositionStr)
                                    cbTS.setCompositionCursor(len(cbTS.compositionString))
                            if cbTS.cin.isInCharDef(cbTS.compositionChar):
                                candidates = cbTS.cin.getCharDef(cbTS.compositionChar)
                                if cbTS.sortByPhrase and candidates:
                                    candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                                candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar, candidates)

            if cbTS.langMode == CHINESE_MODE and cbTS.dayisymbolsmode and len(cbTS.compositionChar) == 1 and (keyCode == VK_SPACE or keyCode == VK_RETURN):
                candidates = cbTS.cin.getCharDef(cbTS.compositionChar)
                if not candidates:
                    cbTS.setCommitString(getattr(cbTS, 'DayiSymbolString', cbTS.compositionChar))
                    self.resetComposition(cbTS)
                elif cbTS.compositionBufferMode and cbTS.directShowCand:
                    self.removeCompositionBufferString(cbTS, 1, True)

            if candidates and not cbTS.phrasemode:
                if not cbTS.selcandmode:
                    if not cbTS.directShowCand:
                        # EndKey 處理 (拼音、注音)
                        if cbTS.useEndKey:
                            if charStr in cbTS.endKeyList and len(cbTS.compositionChar) > 1:
                                if not cbTS.isShowCandidates:
                                    if cbTS.compositionBufferMode:
                                        commitStr = candidates[0]
                                        cbTS.lastCommitString = commitStr
                                        self.setOutputString(cbTS, RCinTable, commitStr)
                                        if cbTS.showPhrase and not cbTS.selcandmode:
                                            cbTS.phrasemode = True
                                        self.resetComposition(cbTS)
                                        cbTS.canSetCommitString = True
                                        cbTS.isShowCandidates = False
                                    else:
                                        cbTS.isShowCandidates = True
                                        cbTS.canUseSelKey = False
                                else:
                                    cbTS.canUseSelKey = True
                            else:
                                if cbTS.isShowCandidates:
                                    cbTS.canUseSelKey = True

                        # 字滿及符號處理 (大易、注音、輕鬆)
                        if cbTS.autoShowCandWhenMaxChar or cbTS.dayisymbolsmode:
                            if len(cbTS.compositionChar) == cbTS.maxCharLength or cbTS.dayisymbolsmode:
                                if not cbTS.isShowCandidates:
                                    if cbTS.compositionBufferMode:
                                        if cbTS.dayisymbolsmode and not len(cbTS.compositionChar) == 1:
                                            commitStr = candidates[0]
                                            cbTS.lastCommitString = commitStr

                                            self.setOutputString(cbTS, RCinTable, commitStr)
                                            if cbTS.showPhrase and not cbTS.selcandmode:
                                                cbTS.phrasemode = True
                                            self.resetComposition(cbTS)
                                            cbTS.canSetCommitString = True
                                            cbTS.isShowCandidates = False
                                    else:
                                        cbTS.isShowCandidates = True
                                        cbTS.canUseSelKey = False
                                else:
                                    if not cbTS.imeDirName == "chephonetic":
                                        cbTS.canUseSelKey = True
                            else:
                                if cbTS.isShowCandidates:
                                    if not cbTS.imeDirName == "chephonetic":
                                        cbTS.canUseSelKey = True

                        if (keyCode == VK_SPACE or keyCode == VK_DOWN) and not cbTS.isShowCandidates:  # 按下空白鍵和向下鍵
                            # 如果只有一個候選字就直接出字或組字編輯模式未啟用直接顯示候選清單
                            if cbTS.compositionBufferMode and not cbTS.directShowCand:
                                if keyCode == VK_SPACE:
                                    commitStr = candidates[0]
                                    cbTS.lastCommitString = commitStr
                                    cbTS.canUseSpaceAsPageKey = False

                                    # 如果使用萬用字元解碼
                                    if cbTS.wildcardQuery.active_for(cbTS.cin, cbTS.compositionChar, cbTS.selWildcardChar):
                                        if not cbTS.client.isUiLess:
                                            cbTS.isShowMessage = True
                                            cbTS.showMessageOnKeyUp = True
                                            cbTS.onKeyUpMessage = cbTS.cin.getCharEncode(commitStr)
                                        cbTS.wildcardQuery.clear()

                                    if cbTS.imeReverseLookup:
                                        if RCinTable.cin is not None:
                                            if not RCinTable.cin.getCharEncode(commitStr) == "":
                                                if not cbTS.client.isUiLess:
                                                    cbTS.isShowMessage = True
                                                    message = RCinTable.cin.getCharEncode(commitStr)
                                                    if not cbTS.client.isMetroApp:
                                                        cbTS.showMessageOnKeyUp = True
                                                        cbTS.onKeyUpMessage = message
                                                    else:
                                                        cbTS.showMessage(message, cbTS.messageDurationTime)
                                        else:
                                            if not cbTS.client.isUiLess:
                                                cbTS.isShowMessage = True
                                                cbTS.showMessageOnKeyUp = True
                                                if cbTS.RCinFileNotExist:
                                                    cbTS.onKeyUpMessage = "反查字根碼表檔案不存在！"
                                                else:
                                                    cbTS.onKeyUpMessage = "反查字根碼表尚在載入中！"

                                    # 如果使用打繁出簡，就轉成簡體中文
                                    if cbTS.outputSimpChinese:
                                        commitStr = cbTS.opencc.convert(commitStr)

                                    if cbTS.compositionBufferMode:
                                        RemoveStringLength = 0
                                        if not cbTS.menusymbolsmode:
                                            for char in cbTS.compositionChar:
                                                if cbTS.cin.isInKeyName(char):
                                                    RemoveStringLength += len(cbTS.cin.getKeyName(char))
                                                else:
                                                    RemoveStringLength += 1
                                        else:
                                            RemoveStringLength = len(cbTS.compositionChar) - 1
                                            cbTS.menusymbolsmode = False
                                        self.setCompositionBufferString(cbTS, commitStr, RemoveStringLength)
                                        self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar, cbTS.compositionBufferCursor)
                                    else:
                                        cbTS.setCommitString(commitStr)

                                    if cbTS.showPhrase:
                                        cbTS.phrasemode = True
                                    self.resetComposition(cbTS)
                                    cbTS.isShowCandidates = False
                                    cbTS.canSetCommitString = True
                                else:
                                    cbTS.isShowCandidates = True
                                    cbTS.canSetCommitString = False
                            else:
                                cbTS.isShowCandidates = True
                                cbTS.canSetCommitString = False
                                if keyCode == VK_SPACE:
                                    cbTS.canUseSpaceAsPageKey = False
                    else:
                        cbTS.isShowCandidates = True
                        cbTS.canSetCommitString = True

                if cbTS.isShowCandidates:
                    view = cbTS.candidateView
                    view.refresh(candidates)
                    candCursor = view.cursor

                    cbTS.setCandidateList(list(view.page_items))

                    if not cbTS.isSelKeysChanged:
                        cbTS.setShowCandidates(True)

                # 多功能前導字元
                if cbTS.multifunctionmode and cbTS.directCommitSymbol and not cbTS.selcandmode:
                    if len(candidates) == 1:
                        cand = candidates[0]
                        if cbTS.compositionBufferMode:
                            self.setCompositionBufferString(cbTS, cand, 0)
                        else:
                            cbTS.setCommitString(cand)
                        self.resetComposition(cbTS)

                if cbTS.isShowCandidates:
                    # 使用選字鍵執行項目或輸出候選字 (判斷集中在 matchSelKey)
                    selKeyIndex = self.matchSelKey(cbTS, keyEvent, charCode, charStr)
                    if selKeyIndex is not None and cbTS.canUseSelKey:
                        if not cbTS.homophoneselpinyinmode:
                            i = selKeyIndex
                            if i < cbTS.candPerPage and i < len(cbTS.candidateList):
                                commitStr = cbTS.candidateList[i]
                                self.addIntelligentSelectCount(cbTS, cbTS.compositionChar, commitStr)
                                cbTS.lastCommitString = commitStr
                                self.setOutputString(cbTS, RCinTable, commitStr)
                                if cbTS.showPhrase and not cbTS.selcandmode:
                                    cbTS.phrasemode = True
                                self.resetComposition(cbTS)

                                if not cbTS.directShowCand:
                                    cbTS.canSetCommitString = True
                                    cbTS.isShowCandidates = False
                        else:
                            i = selKeyIndex
                            cbTS.homophoneselpinyinmode = False
                            cbTS.homophonemode = True
                            cbTS.homophoneChar = cbTS.compositionChar
                            cbTS.isHomophoneChardefs = True
                            cbTS.homophonecandidates = HCinTable.cin.getCharDef(HCinTable.cin.getKeyList(cbTS.homophoneStr)[i])
                            view.replace(cbTS.homophonecandidates)
                    elif keyCode == VK_UP:  # 游標上移
                        view.move(Move.UP)
                    elif keyCode == VK_DOWN and cbTS.canSetCommitString:  # 游標下移
                        view.move(Move.DOWN)
                    elif keyCode == VK_LEFT:  # 游標左移
                        view.move(Move.LEFT)
                    elif keyCode == VK_RIGHT:  # 游標右移
                        view.move(Move.RIGHT)
                    elif keyCode == VK_HOME:  # Home 鍵
                        view.move(Move.HOME)
                    elif keyCode == VK_END:  # End 鍵
                        view.move(Move.END)
                    elif keyCode == VK_PRIOR:  # Page UP 鍵
                        view.move(Move.PAGE_UP)
                    elif keyCode == VK_NEXT:  # Page Down 鍵
                        view.move(Move.PAGE_DOWN)
                    elif cbTS.homophoneQuery and not cbTS.homophonemode and not cbTS.multifunctionmode and not cbTS.fullsymbolsmode and self.isLeadInKey(cbTS, keyEvent): # 同音字查詢啟用下按下前導鍵
                        if HCinTable.cin is not None:
                            commitStr = cbTS.candidateList[candCursor]
                            if HCinTable.cin.isHaveKey(commitStr):
                                if len(HCinTable.cin.getKeyList(commitStr)) > 1:
                                    cbTS.homophonemode = True
                                    cbTS.homophoneselpinyinmode = True
                                    cbTS.homophoneChar = cbTS.compositionChar
                                    cbTS.homophoneStr = commitStr
                                    cbTS.homophonecandidates = HCinTable.cin.getKeyNameList(HCinTable.cin.getKeyList(commitStr))
                                    view.replace(cbTS.homophonecandidates)
                                else:
                                    cbTS.homophonemode = True
                                    cbTS.homophoneChar = cbTS.compositionChar
                                    cbTS.isHomophoneChardefs = True
                                    cbTS.homophonecandidates = HCinTable.cin.getCharDef(HCinTable.cin.getKey(commitStr))
                                    view.replace(cbTS.homophonecandidates)
                    elif ((keyCode == VK_RETURN or (keyCode == VK_SPACE and not cbTS.switchPageWithSpace)) and cbTS.canSetCommitString) or (keyCode == VK_SPACE and len(candidates) == 1 and not cbTS.homophonemode):  # 按下 Enter 鍵或空白鍵(只有一個候選字時直接確認，issue #890)
                        if not cbTS.homophoneselpinyinmode:
                            # 找出目前游標位置的選字鍵 (1234..., asdf...等等)
                            commitStr = cbTS.candidateList[candCursor]
                            self.addIntelligentSelectCount(cbTS, cbTS.compositionChar, commitStr)
                            cbTS.lastCommitString = commitStr
                            self.setOutputString(cbTS, RCinTable, commitStr)
                            if cbTS.showPhrase and not cbTS.selcandmode:
                                cbTS.phrasemode = True
                                if keyCode == VK_SPACE:
                                    cbTS.canUseSpaceAsPageKey = False
                            self.resetComposition(cbTS)

                            if not cbTS.directShowCand:
                                cbTS.isShowCandidates = False
                        else:
                            cbTS.homophoneselpinyinmode = False
                            cbTS.homophonemode = True
                            cbTS.homophoneChar = cbTS.compositionChar
                            cbTS.isHomophoneChardefs = True
                            cbTS.homophonecandidates = HCinTable.cin.getCharDef(HCinTable.cin.getKeyList(cbTS.homophoneStr)[candCursor])
                            view.replace(cbTS.homophonecandidates)
                    elif keyCode == VK_SPACE and cbTS.switchPageWithSpace: # 按下空白鍵
                        if cbTS.canUseSpaceAsPageKey:
                            view.move(Move.PAGE_DOWN, wrap=True)
                    else: # 按下其它鍵，先將候選字游標位址及目前頁數歸零
                        if not cbTS.ctrlsymbolsmode:
                            view.replace(candidates)
                    # 更新選字視窗游標位置及頁數
                    candCursor = view.cursor
                    cbTS.setCandidateCursor(candCursor)
                    cbTS.setCandidateList(list(view.page_items))
            else: # 沒有候選字
                # 按下空白鍵或 Enter 鍵
                if (keyCode == VK_SPACE or keyCode == VK_RETURN) and not cbTS.tempEnglishMode:
                    if len(candidates) == 0:
                        if cbTS.multifunctionmode:
                            if cbTS.compositionChar == leadInKey:
                                if cbTS.compositionBufferMode:
                                    cbTS.compositionBufferType = "english"
                                    self.setCompositionBufferString(cbTS, cbTS.compositionChar, 1)
                                    self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar, cbTS.compositionBufferCursor)
                                else:
                                    cbTS.setCommitString(cbTS.compositionChar)
                                self.resetComposition(cbTS)
                            else:
                                if cbTS.compositionChar[:2] == leadInKey + 'U':
                                    if len(cbTS.compositionChar) > 2:
                                        commitStr = chr(int(cbTS.compositionChar[2:], 16))
                                        cbTS.lastCommitString = commitStr
                                        if not cbTS.client.isUiLess:
                                            cbTS.isShowMessage = True
                                            cbTS.showMessageOnKeyUp = True
                                            cbTS.onKeyUpMessage = cbTS.cin.getCharEncode(commitStr)

                                        if cbTS.compositionBufferMode:
                                            cbTS.compositionBufferType = "menuunicode"
                                            self.setCompositionBufferString(cbTS, commitStr, len(cbTS.compositionChar))
                                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar[2:], cbTS.compositionBufferCursor)
                                        else:
                                            cbTS.setCommitString(commitStr)

                                        if cbTS.showPhrase:
                                            cbTS.phrasemode = True
                                        self.resetComposition(cbTS)
                                    else:
                                        if not cbTS.client.isUiLess:
                                            cbTS.isShowMessage = True
                                            cbTS.showMessage("請輸入 Unicode 編碼...", cbTS.messageDurationTime)
                        else:
                            if not cbTS.client.isUiLess:
                                cbTS.isShowMessage = True
                                cbTS.showMessage("查無組字...", cbTS.messageDurationTime)
                            if cbTS.autoClearCompositionChar:
                                if cbTS.compositionBufferMode:
                                    RemoveStringLength = 0
                                    if not cbTS.compositionChar == '':
                                        RemoveStringLength = self.calcRemoveStringLength(cbTS)
                                    self.removeCompositionBufferString(cbTS, RemoveStringLength, True)
                                self.resetComposition(cbTS)
                            if cbTS.playSoundWhenNonCand:
                                winsound.PlaySound('alert', winsound.SND_ASYNC)
                elif cbTS.useEndKey and charStr in cbTS.endKeyList:
                    if len(candidates) == 0:
                        if not len(cbTS.compositionChar) == 1 and not cbTS.compositionChar == charStrLow:
                            if not cbTS.client.isUiLess:
                                cbTS.isShowMessage = True
                                cbTS.showMessage("查無組字...", cbTS.messageDurationTime)
                            if cbTS.autoClearCompositionChar:
                                if cbTS.compositionBufferMode:
                                    RemoveStringLength = 0
                                    if not cbTS.compositionChar == '':
                                        RemoveStringLength = self.calcRemoveStringLength(cbTS)
                                    self.removeCompositionBufferString(cbTS, RemoveStringLength, True)
                                self.resetComposition(cbTS)
                            if cbTS.playSoundWhenNonCand:
                                winsound.PlaySound('alert', winsound.SND_ASYNC)

                cbTS.setShowCandidates(False)
                cbTS.isShowCandidates = False

        # 聯想字模式
        if PhraseData.phrase is None:
            cbTS.phrasemode = False

        if cbTS.showPhrase and cbTS.phrasemode:
            if self.isNumberChar(keyCode) and keyEvent.isKeyDown(VK_SHIFT) and not cbTS.imeDirName == "chedayi":
                charCode = keyCode
                charStr = chr(charCode)
            phrasecandidates = []
            if cbTS.userphrase.isInCharDef(cbTS.lastCommitString):
                phrasecandidates = cbTS.userphrase.getCharDef(cbTS.lastCommitString)
            if PhraseData.phrase.isInCharDef(cbTS.lastCommitString):
                if len(phrasecandidates) == 0:
                    phrasecandidates = PhraseData.phrase.getCharDef(cbTS.lastCommitString)
                else:
                    if not cbTS.isShowPhraseCandidates:
                        plist = PhraseData.phrase.getCharDef(cbTS.lastCommitString)
                        for pstr in plist:
                            if not pstr in phrasecandidates:
                                phrasecandidates.append(pstr)

            if phrasecandidates:
                view = cbTS.candidateView
                view.refresh(phrasecandidates)
                candCursor = view.cursor


                if cbTS.isShowPhraseCandidates:
                    cbTS.canSetPhraseCommitString = True
                else:
                    cbTS.canSetPhraseCommitString = False

                # 候選清單分頁
                cbTS.setCandidateList(list(view.page_items))
                cbTS.setShowCandidates(True)

                # 使用選字鍵執行項目或輸出候選字 (判斷集中在 matchSelKey)
                selKeyIndex = self.matchSelKey(cbTS, keyEvent, charCode, charStr, phraseWindow=True)
                if selKeyIndex is not None:
                    if cbTS.isShowPhraseCandidates:
                        i = selKeyIndex
                        if i < cbTS.candPerPage and i < len(cbTS.candidateList):
                            commitStr = cbTS.candidateList[i]
                            cbTS.compositionBufferType = "phrase"
                            self.setOutputString(cbTS, RCinTable, commitStr)

                            cbTS.phrasemode = False
                            cbTS.isShowPhraseCandidates = False

                            self.resetComposition(cbTS)

                            if not cbTS.directShowCand:
                                cbTS.canSetCommitString = True
                                cbTS.isShowCandidates = False
                    else:
                        cbTS.isShowPhraseCandidates = True
                elif keyCode == VK_UP:  # 游標上移
                    view.move(Move.UP)
                elif keyCode == VK_DOWN and cbTS.canSetCommitString:  # 游標下移
                    view.move(Move.DOWN)
                elif keyCode == VK_LEFT:  # 游標左移
                    view.move(Move.LEFT)
                elif keyCode == VK_RIGHT:  # 游標右移
                    view.move(Move.RIGHT)
                elif keyCode == VK_HOME:  # Home 鍵
                    view.move(Move.HOME)
                elif keyCode == VK_END:  # End 鍵
                    view.move(Move.END)
                elif keyCode == VK_PRIOR:  # Page UP 鍵
                    view.move(Move.PAGE_UP)
                elif keyCode == VK_NEXT:  # Page Down 鍵
                    view.move(Move.PAGE_DOWN)
                elif keyCode == VK_SPACE and (not cbTS.switchPageWithSpace or len(phrasecandidates) == 1):  # 按下空白鍵(只有一個聯想字時直接確認，issue #890)
                    if cbTS.isShowPhraseCandidates:
                        # 找出目前游標位置的選字鍵 (1234..., asdf...等等)
                        commitStr = cbTS.candidateList[candCursor]
                        cbTS.compositionBufferType = "phrase"
                        self.setOutputString(cbTS, RCinTable, commitStr)

                        cbTS.phrasemode = False
                        cbTS.isShowPhraseCandidates = False

                        self.resetComposition(cbTS)

                        if not cbTS.directShowCand:
                            cbTS.isShowCandidates = False
                elif keyCode == VK_SPACE and cbTS.switchPageWithSpace: # 按下空白鍵(換頁)
                    if cbTS.canUseSpaceAsPageKey:
                        view.move(Move.PAGE_DOWN, wrap=True)
                elif (cbTS.shiftLetterSwitchToEnglish and keyEvent.isKeyDown(VK_SHIFT)
                        and self.isLetterChar(keyCode) and cbTS.langMode == CHINESE_MODE
                        and not cbTS.imeDirName == "cheez"
                        and not keyEvent.isKeyDown(VK_CONTROL) and not keyEvent.isKeyDown(VK_MENU)):
                    # 放棄聯想字候選，直接切成英文模式並輸出字母(issue #890)
                    CommitStr = (self.charCodeToFullshape(cbTS, charCode, keyCode)
                                 if cbTS.shapeMode == FULLSHAPE_MODE else charStr)
                    if cbTS.outputSmallLetterWithShift:
                        CommitStr = charStr.upper() if cbTS.capsStates else charStr.lower()
                    cbTS.setCommitString(CommitStr)
                    cbTS.phrasemode = False
                    cbTS.isShowPhraseCandidates = False
                    self.resetComposition(cbTS)
                    cbTS.langMode = ENGLISH_MODE
                    self.updateLangButtons(cbTS)
                    view.reset_position()
                else: # 按下其它鍵，先將候選字游標位址及目前頁數歸零
                    if cbTS.canSetPhraseCommitString or cbTS.multifunctionmode:
                        cbTS.phrasemode = False
                        cbTS.isShowPhraseCandidates = False
                        self.resetComposition(cbTS)

                        if cbTS.cin.isInKeyName(charStrLow) and not keyEvent.isKeyDown(VK_SHIFT):
                            cbTS.compositionChar = charStrLow
                            keyname = cbTS.cin.getKeyName(charStrLow)

                            if cbTS.imeDirName == "chedayi":
                                if cbTS.selDayiSymbolCharType == 0:
                                    if cbTS.compositionChar == '=':
                                        keyname = cbTS.DayiSymbolString
                                        cbTS.dayisymbolsmode = True
                                else:
                                    if cbTS.compositionChar == "'":
                                        keyname = cbTS.DayiSymbolString
                                        cbTS.dayisymbolsmode = True

                            if not cbTS.compositionBufferMode:
                                cbTS.setCompositionString(keyname)
                                cbTS.setCompositionCursor(len(cbTS.compositionString))

                            if cbTS.directShowCand and not cbTS.dayisymbolsmode:
                                if cbTS.cin.isInCharDef(cbTS.compositionChar):
                                    candidates = cbTS.cin.getCharDef(cbTS.compositionChar)
                                    if cbTS.sortByPhrase and candidates:
                                        candidates = self.sortByPhrase(cbTS, copy.deepcopy(candidates))
                                    candidates = self.sortByIntelligentSelect(cbTS, cbTS.compositionChar, candidates)
                                if candidates:
                                    view.replace(candidates)
                                    cbTS.setCandidateList(list(view.page_items))
                                    cbTS.setShowCandidates(True)
                        elif len(cbTS.compositionChar) == 0 and charStr == leadInKey:
                            cbTS.compositionChar += charStr
                            cbTS.multifunctionmode = True
                            if not cbTS.compositionBufferMode:
                                cbTS.setCompositionString(cbTS.compositionChar)
                        elif keyEvent.isPrintableChar() and not keyEvent.isKeyDown(VK_SHIFT) and cbTS.shapeMode == HALFSHAPE_MODE:
                            if cbTS.compositionBufferMode:
                                self.setCompositionBufferString(cbTS, charStr, 0)
                            else:
                                cbTS.setCommitString(charStr)

                # 更新選字視窗游標位置及頁數
                candCursor = view.cursor
                cbTS.setCandidateCursor(candCursor)
                cbTS.setCandidateList(list(view.page_items))

                if cbTS.showPhrase and cbTS.phrasemode:
                    cbTS.isShowPhraseCandidates = True
            else:
                cbTS.phrasemode = False
                cbTS.isShowPhraseCandidates = False

        if cbTS.langMode == CHINESE_MODE and cbTS.isComposing() and not cbTS.showCandidates:
            if cbTS.closemenu and not cbTS.multifunctionmode and not cbTS.phrasemode and not cbTS.selcandmode:
                if keyCode == VK_RETURN:
                    if cbTS.cin.isInKeyName(cbTS.compositionChar) and len(cbTS.compositionChar) == 1 and self.isSymbolsAndNumberChar(cbTS.compositionChar):
                        cbTS.setCommitString(cbTS.compositionString)
                        self.resetComposition(cbTS)
                        self.resetCompositionBuffer(cbTS)

        if cbTS.autoMoveCursorInBrackets:
            if cbTS.compositionBufferMode:
                if keyCode == VK_SPACE or keyCode == VK_RETURN:
                    moveCursor = False
                    if cbTS.lastCommitString in cbTS.bracketSymbolList:
                        moveCursor = True
                    elif len(cbTS.compositionBufferString) >= 2 and cbTS.compositionBufferCursor >= 2:
                        bracketStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
                        if bracketStr in cbTS.bracketSymbolList:
                            moveCursor = True
                    if moveCursor:
                        cbTS.compositionBufferCursor -= 1
                        cbTS.setCompositionCursor(cbTS.compositionBufferCursor)
                        self.resetComposition(cbTS)
                        cbTS.lastCommitString = ''
                elif len(cbTS.compositionBufferString) >= 2 and cbTS.compositionBufferCursor >= 2 and not cbTS.showCandidates and not keyCode == VK_RIGHT:
                    self.moveCursorInBrackets(cbTS)

        if not cbTS.canUseSpaceAsPageKey:
            cbTS.canUseSpaceAsPageKey = True

        if not cbTS.closemenu:
            cbTS.closemenu = True
        #print('DurationTime: ' + str(time.time() - cbTS.lastKeyDownTime))
        #print('Cursor = ' + str(cbTS.compositionBufferCursor))
        #print('Type = ' + cbTS.compositionBufferType)
        #print(cbTS.compositionBufferChar)

        return True

    # 使用者放開按鍵，在 app 收到前先過濾那些鍵是輸入法需要的。
    # return True，系統會呼叫 onKeyUp() 進一步處理這個按鍵
    # return False，表示我們不需要這個鍵，系統會原封不動把按鍵傳給應用程式
    def filterKeyUp(self, cbTS, keyEvent):
        # 若啟用使用 Shift 鍵切換中英文模式
        if cbTS.cfg.switchLangWithShift:
            # 剛才最後一個按下的鍵，和現在放開的鍵，都是 Shift
            if cbTS.lastKeyEvent and cbTS.lastKeyEvent.keyCode == VK_SHIFT and keyEvent.keyCode == VK_SHIFT:
                # 與 key-down 側共用同一個判定 (shiftTapMatches)：左/右 Shift 設定與
                # 0.5 秒門檻一次決定；shiftToggleHandled 保證同一組輕點只處理一次
                if not cbTS.shiftToggleHandled and self.shiftTapMatches(cbTS, time.time() - cbTS.lastKeyDownTime):
                    # 連續幾次輕點就切幾次；自動重複 (repeatCount > 1) 不另計
                    for _ in range(max(1, cbTS.shiftTapCount)):
                        self.toggleLanguageMode(cbTS)
                    cbTS.showmenu = False
                    cbTS.multifunctionmode = False
                    # 只有還需要編輯區動作（提示訊息或清組字區）時才要求 onKeyUp()
                    cbTS.isLangModeChanged = (
                        (not cbTS.hidePromptMessages and not cbTS.client.isUiLess)
                        or cbTS.showCandidates
                        or len(cbTS.compositionChar) > 0
                        or len(cbTS.compositionBufferString) > 0
                    )
                    cbTS.shiftToggleHandled = True
                cbTS.shiftTapPending = False
                cbTS.shiftTapCount = 0

        # 不管中英文模式，只要放開 CapsLock 鍵，輸入法都須要處理
        if cbTS.lastKeyEvent and cbTS.lastKeyEvent.keyCode == VK_CAPITAL and keyEvent.keyCode == VK_CAPITAL:
            return True

        # 使用 Ctrl + F12 切換簡體/繁體中文
        if cbTS.enableSwitchTCSC and cbTS.lastKeyEvent:
            if keyEvent.isKeyDown(VK_CONTROL) and cbTS.lastKeyEvent.keyCode == VK_F12 and keyEvent.keyCode == VK_F12:
                self.setOutputSimplifiedChinese(cbTS, not cbTS.outputSimpChinese)

        cbTS.lastKeyDownTime = 0.0
        cbTS.lastKeyEvent = None


        # 若切換中英文模式
        if cbTS.isLangModeChanged:
            return True

        # 若切換全形/半形模式
        if cbTS.isShapeModeChanged:
            return True

        if cbTS.isSelKeysChanged:
            return True

        if cbTS.showPhrase and cbTS.phrasemode and cbTS.isShowPhraseCandidates:
            return True

        if cbTS.showMessageOnKeyUp:
            return True

        if cbTS.hideMessageOnKeyUp:
            return True

        return False


    def onKeyUp(self, cbTS, keyEvent):
        keyCode = keyEvent.keyCode
        cbTS.lastKeyDownTime = 0.0
        cbTS.lastKeyEvent = None

        # 若放開 Shift 鍵,且觸發中英文切換（連續幾次輕點就切幾次）
        if cbTS.isLangModeChanged and keyCode == VK_SHIFT:
            cbTS.isLangModeChanged = False
            if not cbTS.hidePromptMessages and not cbTS.client.isUiLess:
                message = '中文模式' if cbTS.langMode == CHINESE_MODE else '英數模式'
                cbTS.isShowMessage = True
                cbTS.showMessage(message, cbTS.messageDurationTime)
            if cbTS.showCandidates or len(cbTS.compositionChar) > 0 or len(cbTS.compositionBufferString) > 0:
                if cbTS.compositionBufferMode and not cbTS.selcandmode:
                    RemoveStringLength = self.calcRemoveStringLength(cbTS)
                    self.removeCompositionBufferString(cbTS, RemoveStringLength, True)
                self.resetComposition(cbTS)

        # 若放開 CapsLock 鍵
        if keyEvent.keyCode == VK_CAPITAL:
            self.updateLangButtons(cbTS)

        if cbTS.isShapeModeChanged:
            cbTS.isShapeModeChanged = False
            if not cbTS.hidePromptMessages and not cbTS.client.isUiLess:
                message = '半形模式' if cbTS.shapeMode == HALFSHAPE_MODE else '全形模式'
                cbTS.isShowMessage = True
                cbTS.showMessage(message, cbTS.messageDurationTime)
            if cbTS.showCandidates or len(cbTS.compositionChar) > 0:
                if cbTS.compositionBufferMode and not cbTS.selcandmode:
                    RemoveStringLength = self.calcRemoveStringLength(cbTS)
                    self.removeCompositionBufferString(cbTS, RemoveStringLength, True)
                self.resetComposition(cbTS)

        if cbTS.isSelKeysChanged:
            cbTS.setCandidateList(cbTS.candidateList)
            if cbTS.isShowCandidates:
                cbTS.setShowCandidates(True)
            cbTS.isSelKeysChanged = False

        if cbTS.showPhrase and cbTS.phrasemode and cbTS.isShowPhraseCandidates:
            cbTS.setShowCandidates(True)

        if cbTS.showMessageOnKeyUp:
            if not cbTS.onKeyUpMessage == "" and not cbTS.client.isUiLess:
                cbTS.showMessage(cbTS.onKeyUpMessage, cbTS.messageDurationTime)
            cbTS.showMessageOnKeyUp = False
            cbTS.onKeyUpMessage = ""

        if cbTS.hideMessageOnKeyUp:
            cbTS.hideMessage()
            cbTS.isShowMessage = False
            cbTS.hideMessageOnKeyUp = False


    def onPreservedKey(self, cbTS, guid):
        cbTS.lastKeyDownTime = 0.0
        cbTS.lastKeyEvent = None
        # some preserved keys registered are pressed
        if guid == SHIFT_SPACE_GUID: # 使用者按下 shift + space
            if not cbTS.enableShiftSpace:
                # 設定在啟用後被取消：不切換全半形，讓空白鍵照常送給應用程式
                return False
            cbTS.isShapeModeChanged = True
            self.toggleShapeMode(cbTS)  # 切換全半形
            return True
        return False


    def onCommand(self, cbTS, commandId, commandType):
        if commandId == ID_SWITCH_LANG and commandType == 0:  # 切換中英文模式
            self.toggleLanguageMode(cbTS)
        elif commandId == ID_SWITCH_SHAPE and commandType == 0:  # 切換全形/半形
            self.toggleShapeMode(cbTS)
        elif commandId == ID_SETTINGS:  # 開啟設定工具
            tool_name = "config"
            config_tool = '"{0}" {1} {2}'.format(os.path.join(self.cinbasecurdir, "configtool.py"), tool_name, cbTS.imeDirName)
            python_exe = sys.executable  # 找到 python 執行檔
            # 使用我們自帶的 python runtime exe 執行 config tool
            # 此處也可以用 subprocess，不過使用 windows API 比較方便
            windll.shell32.ShellExecuteW(None, "open", python_exe, config_tool, self.cinbasecurdir, 0)  # SW_HIDE = 0 (hide the window)
        elif commandId == ID_MODE_ICON: # windows 8 mode icon
            self.toggleLanguageMode(cbTS)  # 切換中英文模式
        elif commandId == ID_WEBSITE: # visit chewing website
            os.startfile("https://github.com/EasyIME/PIME")
        elif commandId == ID_BUGREPORT: # visit bug tracker page
            os.startfile("https://github.com/EasyIME/PIME/issues")
        elif commandId == ID_FORUM:
            os.startfile("https://github.com/EasyIME/forum")
        elif commandId == ID_MOEDICT: # a very awesome online Chinese dictionary
            os.startfile("https://www.moedict.tw/")
        elif commandId == ID_DICT: # online Chinese dictonary
            os.startfile("http://dict.revised.moe.edu.tw/cbdic/")
        elif commandId == ID_SIMPDICT: # a simplified version of the online dictonary
            os.startfile("http://dict.concised.moe.edu.tw/jbdic/")
        elif commandId == ID_LITTLEDICT: # a simplified dictionary for little children
            os.startfile("http://dict.mini.moe.edu.tw/cgi-bin/gdic/gsweb.cgi?o=ddictionary")
        elif commandId == ID_PROVERBDICT: # a dictionary for proverbs (seems to be broken at the moment?)
            os.startfile("http://dict.idioms.moe.edu.tw/cydic/")
        elif commandId == ID_OUTPUT_SIMP_CHINESE:  # 切換簡體中文輸出
            self.setOutputSimplifiedChinese(cbTS, not cbTS.outputSimpChinese)


    # 開啟語言列按鈕選單
    def onMenu(self, cbTS, buttonId):
        # 設定按鈕 (windows 8 mode icon 按鈕也使用同一個選單)
        if buttonId == "settings" or buttonId == "windows-mode-icon":
            # 用 json 語法表示選單結構
            return [
                {"text": "參觀 PIME 官方網站(&W)", "id": ID_WEBSITE},
                {},
                {"text": "PIME 錯誤回報(&B)", "id": ID_BUGREPORT},
                {"text": "PIME 討論區 (&F)", "id": ID_FORUM},
                {},
                {"text": "設定輸入法模組(&C)", "id": ID_SETTINGS},
                {},
                {"text": "網路辭典 (&D)", "submenu": [
                    {"text": "萌典 (moedict)", "id": ID_MOEDICT},
                    {},
                    {"text": "教育部國語辭典", "id": ID_DICT},
                    {"text": "教育部國語辭典簡編本", "id": ID_SIMPDICT},
                    {"text": "教育部國語小字典", "id": ID_LITTLEDICT},
                    {"text": "教育部成語典", "id": ID_PROVERBDICT},
                ]},
                {"text": "輸出簡體中文 (&S)", "id": ID_OUTPUT_SIMP_CHINESE, "checked": cbTS.outputSimpChinese}
            ]
        return None


    # 鍵盤開啟/關閉時會被呼叫 (在 Windows 10 Ctrl+Space 時)
    def onKeyboardStatusChanged(self, cbTS, opened):
        if opened: # 鍵盤開啟
            self.resetComposition(cbTS)
            self.resetCompositionBuffer(cbTS)
        else: # 鍵盤關閉，輸入法停用
            self.resetComposition(cbTS)
            self.resetCompositionBuffer(cbTS)

        # Windows 8 systray IME mode icon
        if cbTS.client.isWindows8Above:
            # 若鍵盤關閉，我們需要把 widnows 8 mode icon 設定為 disabled
            cbTS.changeButton("windows-mode-icon", enable=opened)
        # FIXME: 是否需要同時 disable 其他語言列按鈕？


    # 當中文編輯結束時會被呼叫。若中文編輯不是正常結束，而是因為使用者
    # 切換到其他應用程式或其他原因，導致我們的輸入法被強制關閉，此時
    # forced 參數會是 True，在這種狀況下，要清除一些 buffer
    def onCompositionTerminated(self, cbTS, forced):
        if not cbTS.showmenu and not cbTS.keepComposition:
            self.resetComposition(cbTS)

        if cbTS.compositionBufferMode:
            self.resetCompositionBuffer(cbTS)

        if cbTS.keepComposition:
            cbTS.keepComposition = False

            if cbTS.keepType != "":
                if cbTS.keepType == "menusymbols":
                    if cbTS.compositionChar == cbTS.leadInKey:
                        self.resetComposition(cbTS)
                        cbTS.multifunctionmode = True
                        cbTS.compositionChar = cbTS.leadInKey
                        cbTS.setCompositionString(cbTS.leadInKey)
                if cbTS.keepType == "fullShapeSymbols":
                    if cbTS.fsymbols.isInCharDef(cbTS.compositionChar):
                        fullShapeSymbolsList = cbTS.fsymbols.getCharDef(cbTS.compositionChar)
                        cbTS.fullsymbolsmode = True
                        cbTS.setCompositionString(fullShapeSymbolsList[0])
                if cbTS.keepType == "ctrlsymbols":
                    if cbTS.msymbols.isInCharDef(cbTS.compositionChar):
                        ctrlSymbolsList = cbTS.msymbols.getCharDef(cbTS.compositionChar)
                        cbTS.ctrlsymbolsmode = True
                        cbTS.setCompositionString(ctrlSymbolsList[0])
                cbTS.keepType = ""
            else:
                for cStr in cbTS.compositionChar:
                    if cbTS.cin.isInKeyName(cStr):
                        cbTS.compositionString += cbTS.cin.getKeyName(cStr)
                    elif cbTS.supportWildcard and cbTS.selWildcardChar == "*" and cStr == "*":
                        cbTS.compositionString += "＊"
            cbTS.setCompositionCursor(len(cbTS.compositionString))


    # 切換中英文模式
    def toggleLanguageMode(self, cbTS):
        if cbTS.langMode == CHINESE_MODE:
            cbTS.langMode = ENGLISH_MODE
        elif cbTS.langMode == ENGLISH_MODE:
            cbTS.langMode = CHINESE_MODE
        self.updateLangButtons(cbTS)


    # 切換全形/半形
    def toggleShapeMode(self, cbTS):
        if cbTS.shapeMode == HALFSHAPE_MODE:
            cbTS.shapeMode = FULLSHAPE_MODE
        elif cbTS.shapeMode == FULLSHAPE_MODE:
            cbTS.shapeMode = HALFSHAPE_MODE
        self.updateLangButtons(cbTS)


    # 依照目前輸入法狀態，更新語言列顯示
    def updateLangButtons(self, cbTS):
        # 如果中英文模式發生改變
        icon_name = "chi.ico" if cbTS.langMode == CHINESE_MODE else "eng.ico"
        icon_path = os.path.join(self.icondir, icon_name)
        cbTS.changeButton("switch-lang", icon=icon_path)
        cbTS.capsStates = True if self.getKeyState(VK_CAPITAL) else False

        if cbTS.client.isWindows8Above:  # windows 8 mode icon
            if cbTS.langMode == CHINESE_MODE:
                if cbTS.shapeMode == FULLSHAPE_MODE:
                    if cbTS.outputSimpChinese:
                        icon_name = "sim_full_capson.ico" if cbTS.capsStates else "sim_full_capsoff.ico"
                    else:
                        icon_name = "chi_full_capson.ico" if cbTS.capsStates else "chi_full_capsoff.ico"
                else:
                    if cbTS.outputSimpChinese:
                        icon_name = "sim_half_capson.ico" if cbTS.capsStates else "sim_half_capsoff.ico"
                    else:
                        icon_name = "chi_half_capson.ico" if cbTS.capsStates else "chi_half_capsoff.ico"
            else:
                if cbTS.shapeMode == FULLSHAPE_MODE:
                    icon_name = "eng_full_capson.ico" if cbTS.capsStates else "eng_full_capsoff.ico"
                else:
                    icon_name = "eng_half_capson.ico" if cbTS.capsStates else "eng_half_capsoff.ico"

            icon_path = os.path.join(self.icondir, icon_name)
            cbTS.changeButton("windows-mode-icon", icon=icon_path)

        # 如果全形半形模式改變
        icon_name = "full.ico" if cbTS.shapeMode == FULLSHAPE_MODE else "half.ico"
        icon_path = os.path.join(self.icondir, icon_name)
        cbTS.changeButton("switch-shape", icon=icon_path)


    # 設定輸出成簡體中文
    def setOutputSimplifiedChinese(self, cbTS, outputSimpChinese):
        cbTS.outputSimpChinese = outputSimpChinese
        # 建立 OpenCC instance 用來做繁簡體中文轉換
        if outputSimpChinese:
            if not cbTS.opencc:
                cbTS.opencc = opencc.OpenCC(opencc.OPENCC_DEFAULT_CONFIG_TRAD_TO_SIMP)
        else:
            cbTS.opencc = None
        self.updateLangButtons(cbTS)


    # 按下「`」鍵的選單命令
    def onMenuCommand(self, cbTS, commandId, commandType):
        if commandType == 0:
            if commandId == 0:
                tool_name = "config"
                config_tool = '"{0}" {1} {2}'.format(os.path.join(self.cinbasecurdir, "configtool.py"), tool_name, cbTS.imeDirName)
                python_exe = sys.executable  # 找到 python 執行檔
                # 使用我們自帶的 python runtime exe 執行 config tool
                # 此處也可以用 subprocess，不過使用 windows API 比較方便
                windll.shell32.ShellExecuteW(None, "open", python_exe, config_tool, self.cinbasecurdir, 0)  # SW_HIDE = 0 (hide the window)
            elif commandId == 1:
                self.setOutputSimplifiedChinese(cbTS, not cbTS.outputSimpChinese)
        elif commandType == 1: # 功能開關
            commandItem = cbTS.smenuitems[commandId]
            if commandItem == "fullShapeSymbols":
                cbTS.fullShapeSymbols = not cbTS.fullShapeSymbols
            elif commandItem == "easySymbolsWithShift":
                cbTS.easySymbolsWithShift = not cbTS.easySymbolsWithShift
            elif commandItem == "supportWildcard":
                cbTS.supportWildcard = not cbTS.supportWildcard
            elif commandItem == "autoClearCompositionChar":
                cbTS.autoClearCompositionChar = not cbTS.autoClearCompositionChar
            elif commandItem == "playSoundWhenNonCand":
                cbTS.playSoundWhenNonCand = not cbTS.playSoundWhenNonCand
            elif commandItem == "showPhrase":
                cbTS.showPhrase = not cbTS.showPhrase
            elif commandItem == "sortByPhrase":
                cbTS.sortByPhrase = not cbTS.sortByPhrase
            elif commandItem == "intelligentSelect":
                cbTS.intelligentSelect = not cbTS.intelligentSelect
            elif commandItem == "intelligentSelectRecent":
                cbTS.intelligentSelectRecent = not cbTS.intelligentSelectRecent
            elif commandItem == "intelligentSelectContext":
                cbTS.intelligentSelectContext = not cbTS.intelligentSelectContext
            elif commandItem == "imeReverseLookup":
                cbTS.imeReverseLookup = not cbTS.imeReverseLookup
            elif commandItem == "homophoneQuery":
                cbTS.homophoneQuery = not cbTS.homophoneQuery


    def switchMenuType(self, cbTS, menutype, record=True):
        if record:
            cbTS.prevmenutypelist.append((cbTS.menutype, cbTS.candidateView.snapshot()))
        else:
            cbTS.prevmenutypelist = []
        cbTS.menutype = menutype
        return True


    def closeMenuCand(self, cbTS):
        cbTS.showmenu = False
        cbTS.emojimenumode = False
        cbTS.menutype = 0
        cbTS.prevmenutypelist = []
        self.resetComposition(cbTS)
        return True


    def switchMenuCand(self, cbTS, menutype):
        if menutype == 0:
            menu_OutputSimpChinese = "輸出繁體" if cbTS.outputSimpChinese else "輸出簡體"
            cbTS.menucandidates = ["功能設定", menu_OutputSimpChinese, "功能開關", "特殊符號", "注音符號", "外語文字", "表情符號"]
        if menutype == 2:
            cbTS.menucandidates = cbTS.symbols.getKeyNames()
        if menutype == 5:
            cbTS.menucandidates = cbTS.menucandidates = cbTS.flangs.getKeyNames()
        if menutype == 7:
            cbTS.menucandidates = self.emojimenulist
        if menutype == 8:
            if cbTS.emojitype == 0:
                cbTS.menucandidates = self.emoji.emoticons_keynames
            elif cbTS.emojitype == 1:
                cbTS.menucandidates = self.emoji.pictographs_keynames
            elif cbTS.emojitype == 2:
                cbTS.menucandidates = self.emoji.miscellaneous_keynames
            elif cbTS.emojitype == 3:
                cbTS.menucandidates = self.emoji.dingbats_keynames
            elif cbTS.emojitype == 4:
                cbTS.menucandidates = self.emoji.transport_keynames
            elif cbTS.emojitype == 5:
                cbTS.menucandidates = self.emoji.modifiercolor

    # 重置輸入的字根
    def resetComposition(self, cbTS):
        cbTS.compositionChar = ''
        if not cbTS.compositionBufferMode:
            cbTS.setCompositionString('')
        cbTS.isShowCandidates = False
        cbTS.setCandidateCursor(0)
        cbTS.setCandidateList([])
        cbTS.candidateView.replace([])
        cbTS.setShowCandidates(False)
        cbTS.wildcardQuery.clear()
        cbTS.menumode = False
        cbTS.multifunctionmode = False
        cbTS.menusymbolsmode = False
        cbTS.ctrlsymbolsmode = False
        cbTS.fullsymbolsmode = False
        cbTS.dayisymbolsmode = False
        cbTS.keepComposition = False
        cbTS.homophonemode = False
        cbTS.homophoneselpinyinmode = False
        cbTS.homophoneChar = ''
        cbTS.homophoneStr = ''
        cbTS.isHomophoneChardefs = False
        cbTS.homophonecandidates = []
        cbTS.selcandmode = False
        cbTS.lastCompositionCharLength = 0

    # 重置輸入的字根
    def resetCompositionBuffer(self, cbTS):
        if cbTS.compositionBufferMode:
            cbTS.compositionBufferCursor = 0
            cbTS.compositionBufferString = ''
            cbTS.setCompositionString('')

    # 重置同音字模式
    def resetHomophoneMode(self, cbTS):
        cbTS.homophonemode = False
        cbTS.homophoneselpinyinmode = False
        cbTS.homophoneChar = ''
        cbTS.homophoneStr = ''
        cbTS.isHomophoneChardefs = False
        cbTS.homophonecandidates = []

    # 判斷數字鍵?
    def isNumberChar(self, keyCode):
        return keyCode >= 0x30 and keyCode <= 0x39

    # 判斷符號鍵?
    def isSymbolsChar(self, keyCode):
        return keyCode >= 0xBA and keyCode <= 0xDF

    # 判斷 Ctrl 符號鍵?
    def isCtrlSymbolsChar(self, keyCode):
        return keyCode >= 0xBA and keyCode <= 0xDF and keyCode != 0xBB and keyCode != 0xBD and keyCode != 0xC0

    # 判斷字母鍵?
    def isLetterChar(self, keyCode):
        return keyCode >= 0x41 and keyCode <= 0x5A

    # 判斷符號及數字字元?
    def isSymbolsAndNumberChar(self, char):
        return (ord(char) >= 33 and ord(char) <= 64) or (ord(char) >= 91 and ord(char) <= 96) or (ord(char) >= 123 and ord(char) <= 126)

    # 判斷選字鍵?
    def isInSelKeys(self, cbTS, charCode):
        for key in cbTS.selKeys:
            if ord(key) == charCode:
                return True
        return False

    # 選字鍵列的單一來源 (issue #463/#539)：跟隨本輸入法的 selKeyType 設定，
    # 並在換列時把新列重新掛到 C++ 的候選視窗上
    def syncSelKeys(self, cbTS):
        if cbTS.imeDirName == "chedayi":
            return
        selKeys = cbTS.cfg.getSelKeys()
        cbTS.selKeys = selKeys
        if not self.candselKeys == selKeys:
            self.candselKeys = selKeys
            cbTS.TextService.setSelKeys(cbTS, self.candselKeys)
            cbTS.isSelKeysChanged = True

    # 選字鍵的單一決策表 (issues #463/#539/#665/#710/#730)：
    # 「這個按鍵是不是選字鍵、選這頁的第幾個」全部由這裡回答，
    # 一般候選視窗與聯想字視窗只差在 Shift 規則。回傳選字鍵在所用字元列中的索引，
    # 不是選字鍵則回傳 None。
    def matchSelKey(self, cbTS, keyEvent, charCode, charStr, phraseWindow=False):
        row = cbTS.selKeys
        if not row:
            return None
        digit = None
        if keyEvent.isKeyToggled(VK_NUMLOCK) and VK_NUMPAD0 <= keyEvent.keyCode <= VK_NUMPAD9:
            # 右側小鍵盤數字鍵 (NumLock 亮著) 也是選字鍵
            digit = chr(ord('0') + keyEvent.keyCode - VK_NUMPAD0)
        elif charStr and charStr in row:
            digit = charStr
        if digit is None or digit not in row:
            return None
        if phraseWindow:
            # 聯想字視窗：使用數字列的碼表直接選字，其餘維持 Shift + 數字
            if not self.usesPlainSelKeys(cbTS) and not keyEvent.isKeyDown(VK_SHIFT):
                return None
        elif keyEvent.isKeyDown(VK_SHIFT):
            return None
        index = row.index(digit)
        # 大易的字根列 ('[]-\) 其候選位移向來比索引大 1
        if cbTS.imeDirName == "chedayi":
            index += 1
        return index

    # 以數字列直接選字的碼表 (issue #710)：聯想字視窗不需按 Shift
    def usesPlainSelKeys(self, cbTS):
        return cbTS.imeDirName in PLAIN_SELKEY_IMES

    # 判斷多功能前導字元 (issue #525)：字元或它所對應的虛擬鍵碼相符即算
    def isLeadInKey(self, cbTS, keyEvent):
        leadInKey = getattr(cbTS, 'leadInKey', DEF_LEAD_IN_KEY) or DEF_LEAD_IN_KEY
        if keyEvent.charCode == ord(leadInKey[0]):
            return True
        return keyEvent.keyCode == LEAD_IN_KEY_CODES.get(leadInKey[0], 0)

    # 單按 Shift 切換中英文的單一判定 (issue #394)：key-down 與 key-up 兩側共用
    def shiftTapMatches(self, cbTS, pressedDuration):
        if not cbTS.cfg.switchLangWithShift:
            return False
        which = cbTS.cfg.switchLangWithWhichShift
        if which == SWITCH_LANG_WITH_LEFT_SHIFT and not self.isPressed(cbTS, VK_LSHIFT):
            return False
        if which == SWITCH_LANG_WITH_RIGHT_SHIFT and not self.isPressed(cbTS, VK_RSHIFT):
            return False
        return pressedDuration < 0.5

    # 完成一次（或連續幾次）單按 Shift 的輕點：key-down 與 key-up 兩側共用，
    # 回傳是否有切換。自動重複 (repeatCount > 1) 只算一次輕點。
    def completeShiftTap(self, cbTS, pressedDuration):
        if not self.shiftTapMatches(cbTS, pressedDuration):
            return False
        for _ in range(max(1, getattr(cbTS, 'shiftTapCount', 1))):
            self.applyShiftLanguageToggle(cbTS)
        cbTS.shiftTapCount = 0
        return True

    # 執行一次單按 Shift 的切換：語言模式、語言列按鈕、提示訊息與編輯區
    def applyShiftLanguageToggle(self, cbTS):
        self.toggleLanguageMode(cbTS)
        cbTS.showmenu = False
        cbTS.multifunctionmode = False
        if not cbTS.hidePromptMessages and not cbTS.client.isUiLess:
            message = '中文模式' if cbTS.langMode == CHINESE_MODE else '英數模式'
            cbTS.isShowMessage = True
            cbTS.showMessage(message, cbTS.messageDurationTime)
        if cbTS.showCandidates or len(cbTS.compositionChar) > 0 or len(cbTS.compositionBufferString) > 0:
            if cbTS.compositionBufferMode and not cbTS.selcandmode:
                RemoveStringLength = self.calcRemoveStringLength(cbTS)
                self.removeCompositionBufferString(cbTS, RemoveStringLength, True)
            self.resetComposition(cbTS)

    # 一般字元轉全形
    def charCodeToFullshape(self, cbTS, charCode, keyCode):
        if cbTS.langMode == CHINESE_MODE and cbTS.outputSmallLetterWithShift and self.isLetterChar(keyCode):
            char = chr(charCode).upper() if cbTS.capsStates else chr(charCode).lower()
            charCode = ord(char)

        charStr = ''
        if charCode < 0x0020 or charCode > 0x7e:
            charStr = chr(charCode)
        if charCode == 0x0020: # Spacebar
            charStr = chr(0x3000)
        else:
            charCode += 0xfee0
            charStr = chr(charCode)
        return charStr

    # 符號字元轉全形
    def SymbolscharCodeToFullshape(self, charCode):
        charStr = ''
        if charCode < 0x0020 or charCode > 0x7e:
            charStr = chr(charCode)
        if charCode == 0x0020: # Spacebar
            charStr = chr(0x3000)
        elif charCode == 0x0022: # char(") to char(、)
            charStr = chr(0x3001)
        elif charCode == 0x0027: # char(') to char(、)
            charStr = chr(0x3001)
        elif charCode == 0x002e: # char(.) to char(。)
            charStr = chr(0x3002)
        elif charCode == 0x003c: # char(<) to char(，)
            charStr = chr(0xff0c)
        elif charCode == 0x003e: # char(>) to char(。)
            charStr = chr(0x3002)
        elif charCode == 0x005f: # char(_) to char(－)
            charStr = chr(0xff0d)
        else:
            charCode += 0xfee0
            charStr = chr(charCode)
        return charStr

    def getIntelligentSelectPreviousChar(self, cbTS):
        lastCommitString = getattr(cbTS, 'lastCommitString', '')
        if not isinstance(lastCommitString, str) or not lastCommitString:
            return ''
        return lastCommitString[-1:]

    def sortByIntelligentSelect(self, cbTS, key, candidates):
        if not capabilities.has(cbTS.imeDirName, capabilities.INTELLIGENT_SELECT) or not getattr(cbTS, 'intelligentSelect', False) or not candidates:
            return candidates
        return cbTS.cin.sortByCount(
            key,
            candidates,
            self.getIntelligentSelectPreviousChar(cbTS),
            getattr(cbTS, 'intelligentSelectRecent', True),
            getattr(cbTS, 'intelligentSelectContext', True)
        )

    def addIntelligentSelectCount(self, cbTS, key, commitStr):
        if capabilities.has(cbTS.imeDirName, capabilities.INTELLIGENT_SELECT) and getattr(cbTS, 'intelligentSelect', False) and key:
            cbTS.cin.addCount(key, commitStr, self.getIntelligentSelectPreviousChar(cbTS))

    def sortByPhrase(self, cbTS, candidates):
        sortbyphraselist = []
        if cbTS.userphrase.isInCharDef(cbTS.lastCommitString):
            sortbyphraselist = cbTS.userphrase.getCharDef(cbTS.lastCommitString)
        if PhraseData.phrase.isInCharDef(cbTS.lastCommitString):
            if len(sortbyphraselist) == 0:
                sortbyphraselist = PhraseData.phrase.getCharDef(cbTS.lastCommitString)
            else:
                plist = PhraseData.phrase.getCharDef(cbTS.lastCommitString)
                for pstr in plist:
                    if not pstr in sortbyphraselist:
                        sortbyphraselist.append(pstr)

        i = 0
        if len(sortbyphraselist) > 0:
            for pStr in sortbyphraselist:
                if pStr in candidates:
                    candidates.remove(pStr)
                    candidates.insert(i, pStr)
                    i += 1
        return candidates

    def getKeyState(self, keyCode):
        # The least significant bit indicates toggle state (Win SDK GetKeyState).
        return bool(ctypes.WinDLL("User32.dll").GetKeyState(keyCode) & KEY_STATE_TOGGLED)

    def isPressed(self, cbTS, keyCode):
        lastKeyEvent = getattr(cbTS, 'lastKeyEvent', None)
        if lastKeyEvent is not None:
            return lastKeyEvent.isKeyDown(keyCode)
        return False

    def setCompositionBufferString(self, cbTS, compositionString, removeStringLength):
        compPos1 = cbTS.compositionBufferCursor - removeStringLength
        compPos2 = cbTS.compositionBufferCursor - len(cbTS.compositionBufferString)
        if compPos2 < 0:
            cbTS.compositionBufferString = cbTS.compositionBufferString[:compPos1] + compositionString + cbTS.compositionBufferString[compPos2:]
        else:
            cbTS.compositionBufferString = cbTS.compositionBufferString[:compPos1] + compositionString

        cbTS.compositionBufferCursor += len(compositionString) - removeStringLength
        cbTS.setCompositionString(cbTS.compositionBufferString)
        cbTS.setCompositionCursor(cbTS.compositionBufferCursor)

    def setCompositionBufferChar(self, cbTS, compositionType, compositionChar, compositionCursor):
        if compositionCursor - 1 in cbTS.compositionBufferChar:
            for key in sorted(cbTS.compositionBufferChar.keys(), reverse=True):
                if key >= compositionCursor - 1:
                    cbTS.compositionBufferChar[key + 1] = cbTS.compositionBufferChar.pop(key)
        cbTS.compositionBufferChar[compositionCursor - 1] = [compositionType, compositionChar]

    def removeCompositionBufferString(self, cbTS, removeStringLength, removeBefore):
        if removeBefore:
            compPos1 = cbTS.compositionBufferCursor - removeStringLength
            compPos2 = cbTS.compositionBufferCursor - len(cbTS.compositionBufferString)
            if compPos2 < 0:
                cbTS.compositionBufferString = cbTS.compositionBufferString[:compPos1] + cbTS.compositionBufferString[compPos2:]
            else:
                cbTS.compositionBufferString = cbTS.compositionBufferString[:compPos1]
            cbTS.compositionBufferCursor -= removeStringLength
        else:
            compPos1 = cbTS.compositionBufferCursor
            compPos2 = cbTS.compositionBufferCursor - len(cbTS.compositionBufferString) + removeStringLength
            if compPos2 < 0:
                cbTS.compositionBufferString = cbTS.compositionBufferString[:compPos1] + cbTS.compositionBufferString[compPos2:]
            else:
                cbTS.compositionBufferString = cbTS.compositionBufferString[:compPos1]
            cbTS.compositionBufferCursor = cbTS.compositionBufferCursor

        cbTS.setCompositionString(cbTS.compositionBufferString)
        cbTS.setCompositionCursor(cbTS.compositionBufferCursor)

    def setOutputString(self, cbTS, RCinTable, commitStr):
        # 如果使用萬用字元解碼
        if cbTS.wildcardQuery.active_for(cbTS.cin, cbTS.compositionChar, cbTS.selWildcardChar):
            if not cbTS.client.isUiLess:
                cbTS.isShowMessage = True
                cbTS.showMessageOnKeyUp = True
                cbTS.onKeyUpMessage = cbTS.cin.getCharEncode(commitStr)
            cbTS.wildcardQuery.clear()

        if cbTS.imeReverseLookup:
            if RCinTable.cin is not None:
                if not RCinTable.cin.getCharEncode(commitStr) == "":
                    if not cbTS.client.isUiLess:
                        cbTS.isShowMessage = True
                        message = RCinTable.cin.getCharEncode(commitStr)
                        if not cbTS.client.isMetroApp:
                            cbTS.showMessageOnKeyUp = True
                            cbTS.onKeyUpMessage = message
                        else:
                            cbTS.showMessage(message, cbTS.messageDurationTime)
            else:
                if not cbTS.client.isUiLess:
                    cbTS.isShowMessage = True
                    cbTS.showMessageOnKeyUp = True
                    if cbTS.RCinFileNotExist:
                        cbTS.onKeyUpMessage = "反查字根碼表檔案不存在！"
                    else:
                        cbTS.onKeyUpMessage = "反查字根碼表尚在載入中！"

        if cbTS.homophoneQuery and cbTS.isHomophoneChardefs:
            cbTS.isHomophoneChardefs = False
            if not cbTS.client.isUiLess:
                cbTS.isShowMessage = True
                cbTS.showMessageOnKeyUp = True
                cbTS.onKeyUpMessage = cbTS.cin.getCharEncode(commitStr)

        # 如果使用打繁出簡，就轉成簡體中文
        if cbTS.outputSimpChinese:
            commitStr = cbTS.opencc.convert(commitStr)

        if not cbTS.compositionBufferMode:
            cbTS.setCommitString(commitStr)
        else:
            RemoveStringLength = 0
            if not cbTS.selcandmode:
                if cbTS.menusymbolsmode:
                    RemoveStringLength = len(cbTS.compositionChar) - 1
                    cbTS.menusymbolsmode = False
                elif cbTS.dayisymbolsmode:
                    RemoveStringLength = self.calcRemoveStringLength(cbTS) - 1
                else:
                    RemoveStringLength = self.calcRemoveStringLength(cbTS)
            else:
                self.removeCompositionBufferString(cbTS, 1, False if cbTS.compositionBufferCursor < len(cbTS.compositionBufferString) else True)
            self.setCompositionBufferString(cbTS, commitStr, RemoveStringLength)
            if not cbTS.selcandmode:
                strLength = len(commitStr)
                if strLength > 1:
                    for cStr in commitStr:
                        strLength -= 1
                        if cbTS.compositionBufferType == "msymbols":
                            cChar = cbTS.compositionChar[commitStr.index(cStr)] if cbTS.compositionChar[0] != cbTS.leadInKey else cbTS.compositionChar[commitStr.index(cStr) + 1]
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cChar, cbTS.compositionBufferCursor - strLength)
                        else:
                            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar, cbTS.compositionBufferCursor - strLength)
                else:
                    self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar, cbTS.compositionBufferCursor)

    def setOutputFSymbols(self, cbTS, charStr):
        if cbTS.homophoneQuery and cbTS.homophonemode:
            self.resetHomophoneMode(cbTS)

        cbTS.compositionBufferType = "fsymbols"
        if cbTS.compositionBufferMode and cbTS.directShowCand and cbTS.directOutFSymbols and cbTS.fullsymbolsmode:
            self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar, cbTS.compositionBufferCursor)
            self.resetComposition(cbTS)

        RemoveStringLength = 0
        if cbTS.compositionBufferMode:
            if not cbTS.compositionChar == '':
                RemoveStringLength = self.calcRemoveStringLength(cbTS)

        cbTS.compositionChar = charStr
        fullShapeSymbolsList = cbTS.fsymbols.getCharDef(cbTS.compositionChar)

        if cbTS.compositionBufferMode:
            self.setCompositionBufferString(cbTS, fullShapeSymbolsList[0], RemoveStringLength)
            if not cbTS.directShowCand:
                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cbTS.compositionChar, cbTS.compositionBufferCursor)
                self.resetComposition(cbTS)
        else:
            commitStr = cbTS.compositionString

            if cbTS.directOutFSymbols and cbTS.fullsymbolsmode:
                cbTS.setCommitString(commitStr)
                cbTS.keepComposition = True
                cbTS.keepType = "fullShapeSymbols"

            cbTS.compositionChar = charStr
            cbTS.setCompositionString(fullShapeSymbolsList[0])
            cbTS.setCompositionCursor(len(cbTS.compositionString))
        cbTS.fullsymbolsmode = True

    def calcRemoveStringLength(self, cbTS):
        RemoveStringLength = 0
        if not cbTS.compositionChar == '':
            if cbTS.menusymbolsmode:
                if cbTS.msymbols.isInCharDef(cbTS.compositionChar[1:]):
                    RemoveStringLength = len(cbTS.msymbols.getCharDef(cbTS.compositionChar[1:])[0])
            else:
                for char in cbTS.compositionChar:
                    if cbTS.cin.isInKeyName(char):
                        RemoveStringLength += len(cbTS.cin.getKeyName(char))
                    else:
                        RemoveStringLength += 1
        return RemoveStringLength

    def moveCursorInBrackets(self, cbTS):
        bracketStr = cbTS.compositionBufferString[cbTS.compositionBufferCursor - 2] + cbTS.compositionBufferString[cbTS.compositionBufferCursor - 1]
        if bracketStr in cbTS.bracketSymbolList and cbTS.compositionChar != "":
            strLength = len(bracketStr)
            if cbTS.compositionBufferType == "msymbols" and cbTS.compositionChar[0] == cbTS.leadInKey:
                compChar = cbTS.compositionChar[1:]
            else:
                compChar = cbTS.compositionChar
            if ((cbTS.cin.isInCharDef(cbTS.compositionChar) and bracketStr in cbTS.cin.getCharDef(cbTS.compositionChar)) or
                (cbTS.msymbols.isInCharDef(compChar) and bracketStr in cbTS.msymbols.getCharDef(compChar))):
                for bStr in bracketStr:
                    strLength -= 1
                    if cbTS.compositionBufferType == "msymbols":
                        cChar = cbTS.compositionChar[bracketStr.index(bStr)] if cbTS.compositionChar[0] != cbTS.leadInKey else cbTS.compositionChar[bracketStr.index(bStr) + 1]
                        self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, cChar, cbTS.compositionBufferCursor - strLength)
                    else:
                        self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, compChar, cbTS.compositionBufferCursor - strLength)
            else:
                self.setCompositionBufferChar(cbTS, cbTS.compositionBufferType, compChar, cbTS.compositionBufferCursor)
            cbTS.compositionBufferCursor -= 1
            cbTS.setCompositionCursor(cbTS.compositionBufferCursor)
            self.resetComposition(cbTS)
        elif bracketStr in cbTS.bracketSymbolList and cbTS.compositionBufferType == "fsymbols":
            cbTS.compositionBufferCursor -= 1
            cbTS.setCompositionCursor(cbTS.compositionBufferCursor)
            self.resetComposition(cbTS)


    ################################################################
    # config 相關
    ################################################################
    # 初始化 CinBase 輸入法引擎
    def initCinBaseContext(self, cbTS):
        cfg = cbTS.cfg # 所有 TextService 共享一份設定物件

        if not cbTS.initCinBaseState:
            # 預設英數 or 中文模式
            cbTS.langMode = ENGLISH_MODE if cfg.defaultEnglish else CHINESE_MODE

            # 預設全形 or 半形
            cbTS.shapeMode = FULLSHAPE_MODE if cfg.defaultFullSpace else HALFSHAPE_MODE

            self.updateLangButtons(cbTS)

        # 所有 CheCJTextService 共享一份輸入法碼表
        cbTS.selCinType = cfg.selCinType

        if hasattr(cbTS, 'swkb'):
            del cbTS.swkb
        if hasattr(cbTS, 'symbols'):
            del cbTS.symbols
        if hasattr(cbTS, 'fsymbols'):
            del cbTS.fsymbols
        if hasattr(cbTS, 'flangs'):
            del cbTS.flangs
        if hasattr(cbTS, 'userphrase'):
            del cbTS.userphrase
        if hasattr(cbTS, 'msymbols'):
            del cbTS.msymbols
        if hasattr(cbTS, 'extendtable'):
            del cbTS.extendtable
        if hasattr(cbTS, 'dsymbols'):
            del cbTS.dsymbols

        self.applyConfig(cbTS) # 套用其餘的使用者設定

        datadirs = (cfg.getConfigDir(), cfg.getDataDir())
        swkbPath = cfg.findFile(datadirs, "swkb.dat")
        with io.open(swkbPath, 'r', encoding='utf-8') as fs:
            cbTS.swkb = swkb(fs)

        symbolsPath = cfg.findFile(datadirs, "symbols.dat")
        with io.open(symbolsPath, 'r', encoding='utf-8') as fs:
            cbTS.symbols = symbols(fs)

        fsymbolsPath = cfg.findFile(datadirs, "fsymbols.dat")
        with io.open(fsymbolsPath, 'r', encoding='utf-8') as fs:
            cbTS.fsymbols = fsymbols(fs)

        flangsPath = cfg.findFile(datadirs, "flangs.dat")
        with io.open(flangsPath, 'r', encoding='utf-8') as fs:
            cbTS.flangs = flangs(fs)

        userphrasePath = cfg.findFile(datadirs, "userphrase.dat")
        with io.open(userphrasePath, 'r', encoding='utf-8') as fs:
            cbTS.userphrase = userphrase(fs)

        msymbolsPath = cfg.findFile(datadirs, "msymbols.json")
        with io.open(msymbolsPath, 'r', encoding='utf-8') as fs:
            cbTS.msymbols = msymbols(fs)

        extendtablePath = cfg.findFile(datadirs, "extendtable.dat")
        with io.open(extendtablePath, 'r', encoding='utf8') as fs:
            cbTS.extendtable = extendtable(fs)

        if cbTS.useDayiSymbols:
            dsymbolsPath = cfg.findFile(datadirs, "dsymbols.json")
            with io.open(dsymbolsPath, 'r', encoding='utf8') as fs:
                cbTS.dsymbols = dsymbols(fs)

        if not PhraseData.phrase and not PhraseData.loading:
            loadPhraseData = LoadPhraseData(cbTS, PhraseData)
            loadPhraseData.start()

        cbTS.initCinBaseState = True


    def applyConfig(self, cbTS):
        cfg = cbTS.cfg # 所有 TextService 共享一份設定物件
        cbTS.configVersion = cfg.getVersion()

        # 預設中英文/全半形也跟隨設定檔 (issue #844 同一條路)：這兩個值過去只在
        # initCinBaseContext 的第一次建立時套用，改過設定檔後不會更新。
        cbTS.langMode = ENGLISH_MODE if cfg.defaultEnglish else CHINESE_MODE
        cbTS.shapeMode = FULLSHAPE_MODE if cfg.defaultFullSpace else HALFSHAPE_MODE
        self.updateLangButtons(cbTS)

        # 每列顯示幾個候選字
        try:
            candPerRow = int(cfg.candPerRow)
            if candPerRow <= 0:
                candPerRow = 1
        except (ValueError, TypeError):
            candPerRow = 1
        cbTS.candPerRow = candPerRow

        # 如果程式為 UiLess 模式就取代設定
        if cbTS.client.isUiLess:
            cbTS.candPerRow = 1

        # 每頁顯示幾個候選字
        try:
            candPerPage = int(cfg.candPerPage)
            if candPerPage <= 0:
                candPerPage = 9
        except (ValueError, TypeError):
            candPerPage = 9
        cbTS.candPerPage = candPerPage
        cbTS.candidateView.configure(cbTS.candPerPage, cbTS.candPerRow)

        # 設定 UI 外觀 (字型與字級都跟隨設定，issue #582；粗細 issue #854)
        cbTS.customizeUI(candFontSize = cfg.fontSize,
                        candFontName = cfg.candFontName,
                        candFontWeight = cfg.candFontWeight,
                        candPerRow = cfg.candPerRow,
                        candUseCursor = cfg.cursorCandList,
                        candTextColor = cfg.candTextColor,
                        windowBackgroundColor = cfg.windowBackgroundColor,
                        selKeyColor = cfg.selKeyColor)

        # 設定選字按鍵 (123456..., asdf.... 等)：設定的選字鍵列是單一來源 (issue #463/#539)
        cbTS.selKeys = cfg.getSelKeys()

        # 多功能前導字元 (issue #525)
        cbTS.leadInKey = cfg.leadInKey

        # 按住 Ctrl + 符號鍵輸入特殊符號 (issue #826)
        cbTS.enableCtrlSymbols = cfg.enableCtrlSymbols

        # 押住 Shift 輸出英文時預設小寫?
        cbTS.outputSmallLetterWithShift = cfg.outputSmallLetterWithShift

        # 使用空白鍵作為候選清單換頁鍵?
        cbTS.switchPageWithSpace = cfg.switchPageWithSpace

        # 轉換輸出成簡體中文?
        self.setOutputSimplifiedChinese(cbTS, cfg.outputSimpChinese)

        # 使用 Ctrl+F12 切換繁體/簡體?
        cbTS.enableSwitchTCSC = cfg.enableSwitchTCSC

        # Shift 輸入全形標點?
        cbTS.fullShapeSymbols = cfg.fullShapeSymbols

        # 直接輸出全形標點首個候選符號?
        cbTS.directOutFSymbols = cfg.directOutFSymbols

        # Shift 快速輸入符號?
        cbTS.easySymbolsWithShift = cfg.easySymbolsWithShift

        # Shift + 字母直接切換成英文模式?
        cbTS.shiftLetterSwitchToEnglish = cfg.shiftLetterSwitchToEnglish

        # Shift+空白鍵切換全形/半形?
        cbTS.enableShiftSpace = cfg.enableShiftSpace
        self.syncShiftSpaceHotkey(cbTS)

        # 提示訊息顯示時間?
        cbTS.messageDurationTime = cfg.messageDurationTime

        # 隱藏提示訊息?
        cbTS.hidePromptMessages = cfg.hidePromptMessages

        # 輸出字串後顯示聯想字詞?
        cbTS.showPhrase = cfg.showPhrase

        # 優先以聯想字詞排序候選清單?
        cbTS.sortByPhrase = cfg.sortByPhrase

        # 智慧選字 (依使用者選字頻率自動排序候選清單)?
        cbTS.intelligentSelect = getattr(cfg, 'intelligentSelect', True)
        cbTS.intelligentSelectRecent = getattr(cfg, 'intelligentSelectRecent', True)
        cbTS.intelligentSelectContext = getattr(cfg, 'intelligentSelectContext', True)

        # 拆錯字碼時自動清除輸入字串?
        cbTS.autoClearCompositionChar = cfg.autoClearCompositionChar

        # 拆錯字碼時發出警告嗶聲提示?
        cbTS.playSoundWhenNonCand  = cfg.playSoundWhenNonCand 

        # 直接顯示候選字清單 (不須按空白鍵)?
        cbTS.directShowCand = cfg.directShowCand

        # 標點符號自動確認輸入?
        cbTS.directCommitSymbol = cfg.directCommitSymbol

        # 允許內建符號輸入方式連續輸入?
        cbTS.directOutMSymbols = cfg.directOutMSymbols

        # 支援以萬用字元代替組字字根?
        cbTS.supportWildcard = cfg.supportWildcard

        # 使用的萬用字元?
        if cfg.selWildcardType == 0:
            cbTS.selWildcardChar = 'z'
        elif cfg.selWildcardType == 1:
            cbTS.selWildcardChar = '*'

        # 最大候選字個數?
        cbTS.candMaxItems = cfg.candMaxItems

        # 啟用組字編輯模式?
        cbTS.compositionBufferMode = cfg.compositionBufferMode

        # 自動移動組字游標至括號中間?
        cbTS.autoMoveCursorInBrackets = cfg.autoMoveCursorInBrackets

        # 反查輸入法字根
        cbTS.imeReverseLookup = cfg.imeReverseLookup
        cbTS.selRCinType = cfg.selRCinType

        # 同音字查詢
        cbTS.homophoneQuery = cfg.homophoneQuery
        cbTS.selHCinType = cfg.selHCinType

        # 載入碼表時忽略 Unicode 私用區?
        cbTS.ignorePrivateUseArea = cfg.ignorePrivateUseArea

        # 擴充碼表?
        cbTS.userExtendTable = cfg.userExtendTable
        cbTS.reLoadTable = cfg.reLoadTable
        cbTS.priorityExtendTable = cfg.priorityExtendTable

        # 訊息顯示時間?
        cbTS.messageDurationTime = cfg.messageDurationTime

        if cbTS.imeDirName == "chedayi":
            cbTS.selDayiSymbolCharType = cfg.selDayiSymbolCharType

        return cbTS.currentReply

    # 檢查設定檔是否有被更改，是否需要套用新設定
    def checkConfigChange(self, cbTS, CinTable, RCinTable, HCinTable):
        cfg = cbTS.cfg # 所有 TextService 共享一份設定物件
        cfg.update() # 更新設定檔狀態
        reLoadCinTable = False
        updateExtendTable = False

        if hasattr(cbTS, 'cin'):
            if hasattr(cbTS.cin, 'cincount'):
                cbTS.cin.saveCountFile()

        # 如果有更換輸入法碼表，就重新載入碼表資料
        # The table-affecting rows of the one record list (cinbase.config.
        # CONFIG_RECORDS) drive the reload diff: each row names the CinTable
        # mirror to compare and the effect its change has.
        if not CinTable.loading:
            for record in CONFIG_RECORDS:
                if not record.table_affecting:
                    continue
                key, mirror, effect = record.key, record.mirror, record.effect
                if effect == "reload":
                    if not getattr(CinTable, mirror) == getattr(cfg, key):
                        reLoadCinTable = True
                elif effect == "flag":
                    if getattr(cfg, key):
                        updateExtendTable = True
                        reLoadCinTable = True
                        setattr(cfg, key, False)
                        cfg.save()
                elif effect == "extend":
                    if not getattr(CinTable, mirror) == getattr(cfg, key):
                        updateExtendTable = True
                        reLoadCinTable = True
                elif effect == "priority":
                    if not getattr(CinTable, mirror) == getattr(cfg, key):
                        if cfg.userExtendTable:
                            reLoadCinTable = True
                elif effect == "selkeys":
                    # 選字鍵列的鏡像屬性：改變時重新向 TextService 宣告這組選字鍵
                    # (issue #463/#539，選字、換頁與重新掛上候選視窗都跟隨它)
                    if not getattr(CinTable, 'selKeys', None) == cfg.getSelKeys():
                        CinTable.selKeys = cfg.getSelKeys()
                        cbTS.selKeys = CinTable.selKeys
                        cbTS.TextService.setSelKeys(cbTS, CinTable.selKeys)
                        cbTS.isSelKeysChanged = True

        if cfg.imeReverseLookup or cbTS.imeReverseLookup:
            # 載入反查輸入法碼表
            if not RCinTable.loading and not CinTable.loading:
                if not RCinTable.curCinType == cfg.selRCinType or RCinTable.cin is None:
                    loadRCinFile = LoadRCinTable(cbTS, RCinTable)
                    loadRCinFile.start()

        if cfg.homophoneQuery or cbTS.homophoneQuery:
            # 載入同音字碼表
            if not HCinTable.loading and not CinTable.loading:
                if not HCinTable.curCinType == cfg.selHCinType or HCinTable.cin is None:
                    loadHCinFile = LoadHCinTable(cbTS, HCinTable)
                    loadHCinFile.start()

        # 比較我們先前存的版本號碼，和目前設定檔的版本號
        if cfg.isFullReloadNeeded(cbTS.configVersion):
            # 資料改變需整個 reload，重建一個新的 checj context
            self.initCinBaseContext(cbTS)
        elif cfg.isConfigChanged(cbTS.configVersion):
            # 只有偵測到設定檔變更，需要套用新設定
            self.applyConfig(cbTS)

        if reLoadCinTable or updateExtendTable:
            datadirs = (cfg.getConfigDir(), cfg.getDataDir())
            if updateExtendTable:
                if hasattr(cbTS, 'extendtable'):
                    del cbTS.extendtable
                extendtablePath = cfg.findFile(datadirs, "extendtable.dat")
                with io.open(extendtablePath, encoding='utf-8') as fs:
                    cbTS.extendtable = extendtable(fs)
            if reLoadCinTable:
                cbTS.reLoadCinTable = True
            loadCinFile = LoadCinTable(cbTS, CinTable)
            loadCinFile.start()
        else:
            if not getattr(cbTS, 'cin', None) == CinTable.cin:
                cbTS.cin = CinTable.cin

        if DEBUG_MODE:
            if not cbTS.debugLog == cbTS.debug.debugLog:
                if not CinTable.loading and (not cbTS.imeReverseLookup or not RCinTable.loading) and (not cbTS.homophoneQuery or not HCinTable.loading):
                    cbTS.debug.saveDebugLog(cbTS.debugLog)


CinBase = CinBase()

class PhraseData:
    loading = False
    def __init__(self):
        self.phrase = None
PhraseData = PhraseData()


class LoadPhraseData(threading.Thread):
    def __init__(self, cbTS, PhraseData):
        threading.Thread.__init__(self)
        self.cbTS = cbTS
        self.PhraseData = PhraseData

    def run(self):
        self.PhraseData.loading = True
        try:
            cfg = self.cbTS.cfg
            datadirs = (cfg.getConfigDir(), cfg.getDataDir())

            if hasattr(self.PhraseData.phrase, '__del__'):
                self.PhraseData.phrase.__del__()

            self.PhraseData.phrase = None

            phrasePath = cfg.findFile(datadirs, "phrase.json")
            with io.open(phrasePath, 'r', encoding='utf8') as fs:
                self.PhraseData.phrase = phrase(fs)
        except Exception:
            pass
        finally:
            self.PhraseData.loading = False


_table_executor = concurrent.futures.ThreadPoolExecutor(thread_name_prefix="CinTableLoader")


class LoadCinTable:
    def __init__(self, cbTS, CinTable: CinTableBase):
        self.cbTS = cbTS
        self.CinTable = CinTable

    def start(self):
        if self.cbTS.cfg.selCinType >= len(self.cbTS.cinFileList):
            self.cbTS.cfg.selCinType = 0
        selCinFile = self.cbTS.cinFileList[self.cbTS.cfg.selCinType]
        jsonPath = os.path.join(self.cbTS.jsondir, selCinFile)

        if not self.cbTS.reLoadCinTable and getattr(self.cbTS, 'cin', None) is not None:
            return self.CinTable.future

        self.cbTS.reLoadCinTable = False
        if getattr(self.cbTS, 'cin', None) is not None and hasattr(self.cbTS.cin, '__del__'):
            self.cbTS.cin.__del__()

        self.CinTable.curCinType = self.cbTS.cfg.selCinType
        self.CinTable.userExtendTable = self.cbTS.cfg.userExtendTable
        self.CinTable.priorityExtendTable = self.cbTS.cfg.priorityExtendTable
        self.CinTable.ignorePrivateUseArea = self.cbTS.cfg.ignorePrivateUseArea
        self.CinTable.selKeys = self.cbTS.cfg.getSelKeys()

        def _on_done(fut):
            try:
                res = fut.result()
                if res is not None:
                    self.cbTS.cin = res
                    if hasattr(res, 'extendtable'):
                        self.cbTS.extendtable = res.extendtable
            except Exception:
                pass

        future = _table_executor.submit(self._load_table, jsonPath, selCinFile)
        future.add_done_callback(_on_done)
        self.CinTable.future = future
        return future

    def _load_extendtable(self):
        user_extend_table = getattr(self.cbTS, 'extendtable', None)
        if user_extend_table is not None:
            return user_extend_table
        if self.cbTS.cfg.userExtendTable:
            datadirs = (self.cbTS.cfg.getConfigDir(), self.cbTS.cfg.getDataDir())
            extendtable_path = self.cbTS.cfg.findFile(datadirs, "extendtable.dat")
            with io.open(extendtable_path, encoding='utf-8') as fs:
                return extendtable(fs)
        return {}

    def _load_table(self, jsonPath, selCinFile):
        if DEBUG_MODE:
            self.cbTS.debug.setStartTimer("LoadCinTable")
        try:
            with io.open(jsonPath, 'r', encoding='utf8') as fs:
                cin = Cin(fs, self.cbTS.imeDirName, self.cbTS.ignorePrivateUseArea)

            user_extend_table = self._load_extendtable()
            cin.updateCinTable(
                self.cbTS.cfg.userExtendTable,
                self.cbTS.cfg.priorityExtendTable,
                user_extend_table,
                self.cbTS.cfg.ignorePrivateUseArea
            )
            cin.extendtable = user_extend_table
            return cin
        finally:
            if DEBUG_MODE and selCinFile:
                self.cbTS.debug.setEndTimer("LoadCinTable")
                self.cbTS.debugLog[time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + " [C]"] = (
                    (self.cbTS.debug.info.get('brand') or '')
                    + ":「"
                    + self.cbTS.debug.jsonNameDict[selCinFile]
                    + "」碼表載入時間約為 "
                    + self.cbTS.debug.getDurationTime("LoadCinTable")
                    + " 秒"
                )


class LoadRCinTable:
    def __init__(self, cbTS, RCinTable: CinTableBase):
        self.cbTS = cbTS
        self.RCinTable = RCinTable
        self.rcinFileList = ([
                                "checj.json", "mscj3.json", "mscj3-ext.json", "cj-ext.json", "cnscj.json", "thcj.json", "newcj3.json", "cj5.json", "newcj.json", "scj6.json", "cj-fast.json",
                                "thphonetic.json", "CnsPhonetic.json", "bpmf.json",
                                "tharray.json", "array30.json", "ar30-big.json", "array40.json",
                                "thdayi.json", "dayi4.json", "dayi3.json",
                                "ez.json", "ezsmall.json", "ezmid.json", "ezbig.json",
                                "thpinyin.json", "pinyin.json", "roman.json",
                                "simplecj.json", "simplex.json", "simplex5.json",
                                "liu.json"
                            ])

    def start(self):
        selCinFile = self.rcinFileList[self.cbTS.cfg.selRCinType]
        jsonPath = os.path.join(self.cbTS.jsondir, selCinFile)

        if not os.path.exists(jsonPath):
            self.cbTS.RCinFileNotExist = True
            self.RCinTable.curCinType = self.cbTS.cfg.selRCinType
            self.RCinTable.future = None
            return None

        self.cbTS.RCinFileNotExist = False
        self.RCinTable.curCinType = self.cbTS.cfg.selRCinType

        future = _table_executor.submit(self._load_table, jsonPath, selCinFile)
        self.RCinTable.future = future
        return future

    def _load_table(self, jsonPath, selCinFile):
        if DEBUG_MODE:
            self.cbTS.debug.setStartTimer("LoadRCinTable")
        try:
            with io.open(jsonPath, 'r', encoding='utf8') as fs:
                return RCin(fs, self.cbTS.imeDirName)
        finally:
            if DEBUG_MODE and selCinFile:
                self.cbTS.debug.setEndTimer("LoadRCinTable")
                self.cbTS.debugLog[time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + " [R]"] = (
                    (self.cbTS.debug.info.get('brand') or '')
                    + ":「"
                    + self.cbTS.debug.jsonNameDict[selCinFile]
                    + "」反查碼表載入時間約為 "
                    + self.cbTS.debug.getDurationTime("LoadRCinTable")
                    + " 秒"
                )


class LoadHCinTable:
    def __init__(self, cbTS, HCinTable: CinTableBase):
        self.cbTS = cbTS
        self.HCinTable = HCinTable

    def start(self):
        selCinFile = CinBase.hcinFileList[self.cbTS.cfg.selHCinType]
        jsonPath = os.path.join(self.cbTS.jsondir, selCinFile)
        self.HCinTable.curCinType = self.cbTS.cfg.selHCinType

        future = _table_executor.submit(self._load_table, jsonPath, selCinFile)
        self.HCinTable.future = future
        return future

    def _load_table(self, jsonPath, selCinFile):
        if DEBUG_MODE:
            self.cbTS.debug.setStartTimer("LoadHCinTable")
        try:
            with io.open(jsonPath, 'r', encoding='utf8') as fs:
                return HCin(fs, self.cbTS.imeDirName)
        finally:
            if DEBUG_MODE and selCinFile:
                self.cbTS.debug.setEndTimer("LoadHCinTable")
                self.cbTS.debugLog[time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + " [H]"] = (
                    (self.cbTS.debug.info.get('brand') or '')
                    + ":「"
                    + self.cbTS.debug.jsonNameDict[selCinFile]
                    + "」同音字碼表載入時間約為 "
                    + self.cbTS.debug.getDurationTime("LoadHCinTable")
                    + " 秒"
                )
