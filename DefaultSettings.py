# -*- coding: utf-8 -*-
#default config

from ConfigManager import *


class DefaultSettings:
	def get():
		config = ConfigManager()
		config["general"]={
			"language": "ja-JP",
			"fileVersion": "100",
			"locale": "ja-JP",
			"log_level": "0",
		}
		config["view"]={
			"channel_order": "",  # 空の場合は、起動時にapp.Main.migrateChannelOrderで決める
			"channel_info_in_english": False,
			"font": "bold 'ＭＳ ゴシック' 22 windows-932",
			"colorMode":"normal",
			"textwrapping":"off"
		}
		config["speech"]={
			"reader" : "AUTO"
		}
		config["mainView"]={
			"sizeX": "800",
			"sizeY": "600",
		}
		config["proxy"] = {
			"useManualSetting": False,
			"server": "",
			"port": 8080
		}
		config["play"] = {
			"volume": 100,
			"device": "",
			"bitrate": "320",
		}
		config["user"] = {
			"user": "",
			"pass": "",
		}
		return config

initialValues={}
"""
	この辞書には、ユーザによるキーの削除が許されるが、初回起動時に組み込んでおきたい設定のデフォルト値を設定する。
	ここでの設定はユーザの環境に設定ファイルがなかった場合のみ適用され、初期値として保存される。
"""
