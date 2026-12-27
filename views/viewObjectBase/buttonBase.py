#buttonBase for ViewCreator
#Copyright (C) 2019-2020 Hiroki Fujii <hfujii@hisystron.com>


import ctypes
import wx
from views.viewObjectBase import viewObjectUtil, toolTipBase, controlBase

class button(controlBase.controlBase, wx.Button):
    def __init__(self, *pArg, **kArg):
        self.focusFromKbd = viewObjectUtil.popArg(kArg, "enableTabFocus", True)     #キーボードフォーカスの初期値
        super().__init__(*pArg, **kArg)
        if not self.focusFromKbd:
            self._removeTabStop()
        self.Bind(wx.EVT_ENTER_WINDOW, self.onMouseEnter)
        self.Bind(wx.EVT_LEAVE_WINDOW, self.onMouseLeave)
        # ツールチップ
        self.toolTipObject = toolTipBase.toolTip #ツールチップオブジェクトを指定
        self.enableToolTip = False

    
    def _removeTabStop(self):
        """
        ウィンドウスタイルからWS_TABSTOPを外します。

        Ctrl+Tabによる移動はWindows標準の処理で行われ、AcceptsFocusFromKeyboardの値が参照されないためです。
        """
        GWL_STYLE = -16
        WS_TABSTOP = 0x00010000
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(self.GetHandle(), GWL_STYLE)
        user32.SetWindowLongW(self.GetHandle(), GWL_STYLE, style & ~WS_TABSTOP)

    def setToolTip(self, label=None):
        """
        ツールチップをセット、またはチップラベルを変更します。

        :param str/None label: ラベル。デフォルトはボタンラベルと同期
        """
        self.toolTipLabel = label
        if self.enableToolTip == False:
            self.enableToolTip = True
            self.toolTip = None
        elif self.enableToolTip and self.toolTip != None:
            if self.toolTipLabel == None: self.toolTip.refresh(label=self.Label)
            else: self.toolTip.refresh(label=self.toolTipLabel)
    
    def onMouseEnter(self, evt):
        if self.enableToolTip and self.toolTip == None:
            if self.toolTipLabel == None:
                self.toolTip = self.toolTipObject(self, self.ClientToScreen(evt.GetPosition()), self.Label, self.GetBackgroundColour(), self.GetForegroundColour(), self.GetFont())
            else:
                self.toolTip = self.toolTipObject(self, self.ClientToScreen(evt.GetPosition()), self.toolTipLabel, self.GetBackgroundColour(), self.GetForegroundColour(), self.GetFont())
    
    def onMouseLeave(self, evt):
        if self.enableToolTip and self.toolTip != None:
            self.toolTip.destroy()
            self.toolTip = None
