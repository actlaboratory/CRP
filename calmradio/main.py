# main module of Calmradio

from calmradio.api import Api
from ConfigManager import ConfigManager
import constants
import errorCodes
import globalVars
import logging
import stringCompare


class Calmradio:
    def __init__(self):
        self.log = logging.getLogger("%s.%s" % (constants.LOG_PREFIX, "calmradio.main"))
        self.api = Api()
        self.config: ConfigManager = globalVars.app.config
        self._user = ""
        self._isActive = False
        self._token = ""
        # アプリの言語の変更は再起動後に有効になるため、起動時の値を使い続ける。"ja-JP" -> "ja"
        self._appLocale = self.config.getstring("general", "language", "ja-JP").split("-")[0]
        # 取得済みのデータ。{言語: (metadata, channels)}
        self._data = {}

    def auth(self):
        self.log.debug("Authorization started.")
        user = self.config["user"]["user"]
        pass_ = self.config["user"]["pass"]
        if not user or not pass_:
            # not configured
            self.log.debug("Username or password is not configured.")
            self._user = ""
            self._isActive = False
            self._token = ""
            return
        data = self.api.getToken(user, pass_)
        if data == errorCodes.CONNECTION_ERROR:
            return errorCodes.CONNECTION_ERROR
        if "error" in data:
            self.log.debug("API returned error.")
            self._user = ""
            self._isActive = False
            self._token = ""
            return errorCodes.LOGIN_FAILED
        self._user = user
        self._isActive = data["membership"] == "active"
        self._token = data["token"]
        self.log.debug("Authorization succeeded. isActive: %s" % self._isActive)

    def isActive(self):
        return self._isActive

    def getToken(self):
        return self._token

    def getUser(self):
        return self._user

    def _getLocale(self):
        # 機械翻訳が不正確なことがあるため、アプリの言語に関係なく英語で表示できるようにしている
        if self.config.getboolean("view", "channel_info_in_english", False):
            return "en"
        return self._appLocale

    def _getOrder(self):
        return self.config.getstring("view", "channel_order", constants.CHANNEL_ORDER_NAME, constants.AVAILABLE_CHANNEL_ORDER)

    def _getData(self, locale):
        """指定した言語のメタデータとチャンネル一覧を返す。未取得の場合だけAPIから取得する

        Returns:
            tuple: (metadata, channels)。接続エラー時はerrorCodes.CONNECTION_ERROR
        """
        if locale not in self._data:
            data = self._fetchData(locale)
            if data == errorCodes.CONNECTION_ERROR:
                return errorCodes.CONNECTION_ERROR
            self._data[locale] = data
        return self._data[locale]

    def _fetchData(self, locale):
        metadata = self.api.getMetadata(locale)
        if metadata == errorCodes.CONNECTION_ERROR:
            return errorCodes.CONNECTION_ERROR
        channels = self.api.getChannels(locale)
        if channels == errorCodes.CONNECTION_ERROR:
            return errorCodes.CONNECTION_ERROR
        # エラーの内容がJSONで返ることがあるため、必要な項目があるか確かめる
        try:
            valid = all(isinstance(i, list) for i in (metadata["metadata"]["rows"], metadata["metadata"]["categories"], channels["channels"]))
        except (KeyError, TypeError):
            valid = False
        if not valid:
            self.log.error("Unexpected response from API. locale: %s" % locale)
            return errorCodes.CONNECTION_ERROR
        return metadata, channels

    def needsFetch(self):
        """現在の設定で一覧を組み立てるために、APIからの取得が必要ならTrueを返す"""
        locales = {self._getLocale()}
        if self._getOrder() == constants.CHANNEL_ORDER_ENGLISH:
            locales.add("en")
        return not locales <= self._data.keys()

    def getAllChannels(self, reload=False):
        """ジャンル、カテゴリー、チャンネルの一覧を返す

        Args:
            reload: Trueの場合、取得済みのデータを使わずに取得し直す

        Returns:
            dict: {Genre: {Category: [Channel, ...]}}。接続エラー時はerrorCodes.CONNECTION_ERROR
        """
        locale = self._getLocale()
        if reload:
            data = self._fetchData(locale)
            if data == errorCodes.CONNECTION_ERROR:
                return errorCodes.CONNECTION_ERROR
            # ほかの言語のデータも古いため、次に必要になったときに取得し直す
            self._data = {locale: data}
        data = self._getData(locale)
        if data == errorCodes.CONNECTION_ERROR:
            return errorCodes.CONNECTION_ERROR
        metadata, channels = data

        order = self._getOrder()
        english = None
        if order == constants.CHANNEL_ORDER_ENGLISH:
            english = self._getData("en")
            if english == errorCodes.CONNECTION_ERROR:
                # 並べ替えに使うだけなので、一覧は名前順で表示する
                self.log.warning("Failed to get English names. Channels are sorted by displayed names.")
                order = constants.CHANNEL_ORDER_NAME
        categoryKey = channelKey = None
        if order == constants.CHANNEL_ORDER_NAME:
            nameKey = stringCompare.getSortKey("ja-JP" if locale == "ja" else "en-US")
            categoryKey = channelKey = lambda x: nameKey(x.getName())
        elif order == constants.CHANNEL_ORDER_ENGLISH:
            nameKey = stringCompare.getSortKey("en-US")
            categoryNames = {i["id"]: i["title"].strip() for i in english[0]["metadata"]["categories"]}
            channelNames = {i["id"]: i["title"].strip() for i in english[1]["channels"]}
            # 英語の一覧にないものは、表示中の名前で代用する
            categoryKey = lambda x: nameKey(categoryNames.get(x.getId(), x.getName()))
            channelKey = lambda x: nameKey(channelNames.get(x.getId(), x.getName()))
        categories = {i["id"]: i for i in metadata["metadata"]["categories"]}
        channels = {i["id"]: Channel(i) for i in channels["channels"]}
        # 「Most Popular Channels」などの特集はジャンル以外のkindなので除外する
        genres = [i for i in metadata["metadata"]["rows"] if i["kind"] == "genre"]
        genres = sorted(genres, key=lambda x: x["position"])
        ret = {}
        for genre in genres:
            categoryDict = {}
            for categoryId in genre["categories"]:
                if categoryId not in categories:
                    continue
                category = categories[categoryId]
                lst = [channels[i] for i in category["channels"] if i in channels]
                if not lst:
                    continue
                if channelKey:
                    lst = sorted(lst, key=channelKey)
                categoryDict[Category(category)] = lst
            if not categoryDict:
                continue
            if categoryKey:
                categoryDict = dict(sorted(categoryDict.items(), key=lambda x: categoryKey(x[0])))
            ret[Genre(genre)] = categoryDict
        return ret

class Genre:
    def __init__(self, data):
        self._data = data

    def getId(self):
        return self._data["id"]

    def getName(self):
        return self._data["title"].strip()

class Category:
    def __init__(self, data):
        self._data = data

    def getId(self):
        return self._data["id"]

    def getName(self):
        return self._data["title"].strip()

class Channel:
    def __init__(self, data):
        self._data = data

    def getId(self):
        return self._data["id"]

    def getName(self):
        return self._data["title"].strip()

    def _getAlternativeStream(self):
        """代替ストリームを返す。ない場合はNone

        公式Webプレイヤーはvip[1]だけを使うが、vip[1]がvip[0]と同じIDで、
        vip[2]以降に別のIDがあるチャンネルがある。そのようなチャンネルでも
        切り替えられるよう、vip[0]とIDが違う最初のストリームを代替ストリームとする。
        """
        vip = self._data["vip"]
        for stream in vip[1:]:
            if stream["id"] != vip[0]["id"]:
                return stream
        return None

    def hasAlternativeStream(self):
        return self._getAlternativeStream() is not None

    def _getVipStream(self, alternative=False):
        if alternative:
            stream = self._getAlternativeStream()
            if stream:
                return stream
        return self._data["vip"][0]

    def _getFreeStream(self):
        if not self._data["free"]:
            return None
        return self._data["free"][0]

    def getDescription(self):
        return self._data["description"]

    def getRecentTracks(self):
        ret = {"vip": self._getVipStream()["recent_tracks"]}
        alternative = self._getAlternativeStream()
        if alternative:
            ret["alternative"] = alternative["recent_tracks"]
        free = self._getFreeStream()
        if free:
            ret["free"] = free["recent_tracks"]
        return ret

    def generatePlaybackUrl(self, calmradio, config, alternative=False):
        """再生URLを生成する
        
        Args:
            calmradio: Calmradioオブジェクト（認証情報を取得するため）
            config: ConfigManagerオブジェクト（設定を取得するため）
            alternative: Trueの場合、代替ストリームのURLを生成する。
                プレミアム会員でない場合や、代替ストリームがない場合は無視する
        
        Returns:
            tuple: (url, recentKey, errorCode)
            - url: 生成されたURL（エラー時はNone）
            - recentKey: "vip"、"alternative"、"free"のいずれか（エラー時はNone）
            - errorCode: エラーコード（成功時はNone）
        """
        import urllib.parse
        
        result = calmradio.auth()
        if result == errorCodes.CONNECTION_ERROR:
            return None, None, errorCodes.CONNECTION_ERROR
        if result == errorCodes.LOGIN_FAILED:
            return None, None, errorCodes.LOGIN_FAILED
        
        if calmradio.isActive():
            # premium
            bitrate = config.getstring("play", "bitrate", "320", constants.AVAILABLE_BITRATE)
            if alternative and self.hasAlternativeStream():
                url = self._getVipStream(True)["streams"][bitrate]
                recentKey = "alternative"
            else:
                url = self._getVipStream()["streams"][bitrate]
                recentKey = "vip"
        else:
            free = self._getFreeStream()
            if not free:
                return None, None, errorCodes.NOT_SUPPORTED
            url = free["streams"]["128"]
            recentKey = "free"
        
        if calmradio.getUser():
            url = url.replace("https://", "https://%s:%s@" % (urllib.parse.quote(calmradio.getUser()), urllib.parse.quote(calmradio.getToken())))
        
        return url, recentKey, None
