# -*- coding: utf-8 -*-
# Application Main

import os
import AppBase
import constants
import update
import globalVars
import proxyUtil
from calmradio.main import Calmradio
from player import Player
import soundPlayer.player


class Main(AppBase.MainBase):
	def __init__(self):
		super().__init__()

	def initialize(self):
		self.setGlobalVars()
		self.migrateChannelOrder()
		# プロキシの設定を適用
		self.proxyEnviron = proxyUtil.virtualProxyEnviron()
		self.setProxyEnviron()
		# アップデートを実行
		if self.config.getboolean("general", "update"):
			globalVars.update.update(True)
		# メインビューを表示
		from views import main
		self.calmradio = Calmradio()
		self.player = Player()
		self.hMainView = main.MainView()
		self.hMainView.refreshChannels()
		self.hMainView.Show()
		return True

	def migrateChannelOrder(self):
		"""チャンネル一覧の並び順が未設定なら、Version 1.1.0までの設定（view.sort）から決める"""
		if self.config["view"]["channel_order"] == "":
			if self.config.getboolean("view", "sort", True):
				self.config["view"]["channel_order"] = constants.CHANNEL_ORDER_NAME
			else:
				self.config["view"]["channel_order"] = constants.CHANNEL_ORDER_SITE
		self.config.remove_option("view", "sort")

	def setProxyEnviron(self):
		if self.config.getboolean("proxy", "usemanualsetting", False) == True:
			self.proxyEnviron.set_environ(self.config["proxy"]["server"], self.config.getint("proxy", "port", 8080, 0, 65535))
		else:
			self.proxyEnviron.set_environ()
		if "http_proxy" in os.environ:
			soundPlayer.player.setProxy(os.environ["http_proxy"])

	def setGlobalVars(self):
		globalVars.update = update.update()
		return

	def OnExit(self):
		# 設定の保存やリソースの開放など、終了前に行いたい処理があれば記述できる
		# ビューへのアクセスや終了の抑制はできないので注意。

		# アップデート
		globalVars.update.runUpdate()

		# 戻り値は無視される
		return 0
