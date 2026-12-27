# -*- coding: utf-8 -*-
# string comparison using Windows collation

# WindowsのCompareStringExを使い、文字列をその言語の規則に沿った順に並べる。
# 引数、フラグ、戻り値の仕様:
# https://learn.microsoft.com/ja-jp/windows/win32/api/stringapiset/nf-stringapiset-comparestringex

import ctypes
import functools

# 比べ方を指定するフラグ（数値の出典はWindows SDKのWinNls.h）
NORM_IGNORECASE = 0x00000001  # 大文字と小文字を区別しない
NORM_IGNOREKANATYPE = 0x00010000  # ひらがなとカタカナを区別しない
NORM_IGNOREWIDTH = 0x00020000  # 全角と半角を区別しない

_compareStringEx = ctypes.WinDLL("kernel32").CompareStringEx
_compareStringEx.argtypes = [
	ctypes.c_wchar_p, ctypes.c_uint32,  # ロケール名、フラグ
	ctypes.c_wchar_p, ctypes.c_int,  # 1つ目の文字列と長さ
	ctypes.c_wchar_p, ctypes.c_int,  # 2つ目の文字列と長さ
	ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ssize_t  # 使わない引数
]
_compareStringEx.restype = ctypes.c_int


def getSortKey(localeName):
	"""指定したロケール（"ja-JP"など）の規則で並べるための、sortedのkeyに渡す関数を返す"""
	flags = NORM_IGNORECASE | NORM_IGNOREKANATYPE | NORM_IGNOREWIDTH

	def compare(a, b):
		# 長さに-1を渡すと、自動で調べられる
		result = _compareStringEx(localeName, flags, a, -1, b, -1, None, None, 0)
		if result == 0:
			# 比較に失敗した場合は、文字コード順で比べる
			a, b = a.lower(), b.lower()
			return (a > b) - (a < b)
		# 戻り値は、aが先なら1、同じなら2、bが先なら3。2を引いて負、0、正に直す
		return result - 2

	return functools.cmp_to_key(compare)
