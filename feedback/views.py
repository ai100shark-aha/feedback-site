from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from .models import Lesson, FeedbackRecord, GuideBook, QuizSet, Question, StudentAnswer
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import os
import json
import threading
import re
import io
import base64
from collections import OrderedDict, defaultdict

_SHEET_CACHE = {'sheet': None, 'at': 0}


def get_sheet():
    """구글 시트 첫 탭 반환. 인증·연결은 10분 동안 재사용해 페이지 이동을 빠르게 합니다."""
    import time
    if _SHEET_CACHE['sheet'] is not None and time.time() - _SHEET_CACHE['at'] < 600:
        return _SHEET_CACHE['sheet']
    sheet = _open_sheet()
    _SHEET_CACHE['sheet'], _SHEET_CACHE['at'] = sheet, time.time()
    return sheet


def _open_sheet():
    scope = [
        'https://spreadsheets.google.com/feeds',
        'https://www.googleapis.com/auth/drive'
    ]
    creds_json = os.environ.get('GOOGLE_CREDENTIALS')
    if creds_json:
        creds_dict = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
    else:
        creds_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'credentials.json')
        creds = Credentials.from_service_account_file(creds_path, scopes=scope)
    client = gspread.authorize(creds)
    sheet = client.open_by_key('1A7awsXWOu-WPiRjY6vk8rPEhBh8PpGiTp3pGAlellsM').sheet1
    return sheet

LESSONS = [
    # 8반 (수목금)
    {'id': 101, 'title': '8반 - 1차시', 'date': '2026-04-15', 'class': '8반'},
    {'id': 102, 'title': '8반 - 2차시', 'date': '2026-04-16', 'class': '8반'},
    {'id': 103, 'title': '8반 - 3차시', 'date': '2026-04-17', 'class': '8반'},
    {'id': 104, 'title': '8반 - 4차시', 'date': '2026-04-22', 'class': '8반'},
    {'id': 105, 'title': '8반 - 5차시', 'date': '2026-04-23', 'class': '8반'},
    {'id': 106, 'title': '8반 - 6차시', 'date': '2026-04-24', 'class': '8반'},
    {'id': 107, 'title': '8반 - 7차시', 'date': '2026-04-29', 'class': '8반'},
    {'id': 108, 'title': '8반 - 8차시', 'date': '2026-04-30', 'class': '8반'},
    {'id': 109, 'title': '8반 - 9차시', 'date': '2026-05-01', 'class': '8반'},
    {'id': 110, 'title': '8반 - 10차시', 'date': '2026-05-07', 'class': '8반'},
    {'id': 111, 'title': '8반 - 11차시', 'date': '2026-05-08', 'class': '8반'},
    {'id': 112, 'title': '8반 - 12차시', 'date': '2026-05-09', 'class': '8반'},
    {'id': 113, 'title': '8반 - 13차시', 'date': '2026-05-13', 'class': '8반'},
    {'id': 114, 'title': '8반 - 14차시', 'date': '2026-05-14', 'class': '8반'},
    {'id': 115, 'title': '8반 - 15차시', 'date': '2026-05-15', 'class': '8반'},
    {'id': 116, 'title': '8반 - 16차시', 'date': '2026-05-20', 'class': '8반'},
    {'id': 117, 'title': '8반 - 17차시', 'date': '2026-05-21', 'class': '8반'},
    {'id': 118, 'title': '8반 - 18차시', 'date': '2026-05-22', 'class': '8반'},
    {'id': 119, 'title': '8반 - 19차시', 'date': '2026-05-27', 'class': '8반'},
    {'id': 120, 'title': '8반 - 20차시', 'date': '2026-05-28', 'class': '8반'},
    {'id': 121, 'title': '8반 - 21차시', 'date': '2026-05-29', 'class': '8반'},
    {'id': 122, 'title': '8반 - 22차시', 'date': '2026-06-03', 'class': '8반'},
    {'id': 123, 'title': '8반 - 23차시', 'date': '2026-06-04', 'class': '8반'},
    {'id': 124, 'title': '8반 - 24차시', 'date': '2026-06-05', 'class': '8반'},
    {'id': 125, 'title': '8반 - 25차시', 'date': '2026-06-10', 'class': '8반'},
    {'id': 126, 'title': '8반 - 26차시', 'date': '2026-06-11', 'class': '8반'},
    {'id': 127, 'title': '8반 - 27차시', 'date': '2026-06-12', 'class': '8반'},
    {'id': 128, 'title': '8반 - 28차시', 'date': '2026-06-17', 'class': '8반'},
    {'id': 129, 'title': '8반 - 29차시', 'date': '2026-06-18', 'class': '8반'},
    {'id': 130, 'title': '8반 - 30차시', 'date': '2026-06-19', 'class': '8반'},
    {'id': 131, 'title': '8반 - 31차시', 'date': '2026-06-24', 'class': '8반'},
    {'id': 132, 'title': '8반 - 32차시', 'date': '2026-06-25', 'class': '8반'},
    {'id': 133, 'title': '8반 - 33차시', 'date': '2026-06-26', 'class': '8반'},
    {'id': 134, 'title': '8반 - 34차시', 'date': '2026-07-01', 'class': '8반'},
    {'id': 135, 'title': '8반 - 35차시', 'date': '2026-07-02', 'class': '8반'},
    {'id': 136, 'title': '8반 - 36차시', 'date': '2026-07-03', 'class': '8반'},
    {'id': 137, 'title': '8반 - 37차시', 'date': '2026-07-08', 'class': '8반'},
    {'id': 138, 'title': '8반 - 38차시', 'date': '2026-07-09', 'class': '8반'},
    {'id': 139, 'title': '8반 - 39차시', 'date': '2026-07-10', 'class': '8반'},
    # 9반 (수목금)
    {'id': 201, 'title': '9반 - 1차시', 'date': '2026-04-15', 'class': '9반'},
    {'id': 202, 'title': '9반 - 2차시', 'date': '2026-04-16', 'class': '9반'},
    {'id': 203, 'title': '9반 - 3차시', 'date': '2026-04-17', 'class': '9반'},
    {'id': 204, 'title': '9반 - 4차시', 'date': '2026-04-22', 'class': '9반'},
    {'id': 205, 'title': '9반 - 5차시', 'date': '2026-04-23', 'class': '9반'},
    {'id': 206, 'title': '9반 - 6차시', 'date': '2026-04-24', 'class': '9반'},
    {'id': 207, 'title': '9반 - 7차시', 'date': '2026-04-29', 'class': '9반'},
    {'id': 208, 'title': '9반 - 8차시', 'date': '2026-04-30', 'class': '9반'},
    {'id': 209, 'title': '9반 - 9차시', 'date': '2026-05-01', 'class': '9반'},
    {'id': 210, 'title': '9반 - 10차시', 'date': '2026-05-07', 'class': '9반'},
    {'id': 211, 'title': '9반 - 11차시', 'date': '2026-05-08', 'class': '9반'},
    {'id': 212, 'title': '9반 - 12차시', 'date': '2026-05-09', 'class': '9반'},
    {'id': 213, 'title': '9반 - 13차시', 'date': '2026-05-13', 'class': '9반'},
    {'id': 214, 'title': '9반 - 14차시', 'date': '2026-05-14', 'class': '9반'},
    {'id': 215, 'title': '9반 - 15차시', 'date': '2026-05-15', 'class': '9반'},
    {'id': 216, 'title': '9반 - 16차시', 'date': '2026-05-20', 'class': '9반'},
    {'id': 217, 'title': '9반 - 17차시', 'date': '2026-05-21', 'class': '9반'},
    {'id': 218, 'title': '9반 - 18차시', 'date': '2026-05-22', 'class': '9반'},
    {'id': 219, 'title': '9반 - 19차시', 'date': '2026-05-27', 'class': '9반'},
    {'id': 220, 'title': '9반 - 20차시', 'date': '2026-05-28', 'class': '9반'},
    {'id': 221, 'title': '9반 - 21차시', 'date': '2026-05-29', 'class': '9반'},
    {'id': 222, 'title': '9반 - 22차시', 'date': '2026-06-03', 'class': '9반'},
    {'id': 223, 'title': '9반 - 23차시', 'date': '2026-06-04', 'class': '9반'},
    {'id': 224, 'title': '9반 - 24차시', 'date': '2026-06-05', 'class': '9반'},
    {'id': 225, 'title': '9반 - 25차시', 'date': '2026-06-10', 'class': '9반'},
    {'id': 226, 'title': '9반 - 26차시', 'date': '2026-06-11', 'class': '9반'},
    {'id': 227, 'title': '9반 - 27차시', 'date': '2026-06-12', 'class': '9반'},
    {'id': 228, 'title': '9반 - 28차시', 'date': '2026-06-17', 'class': '9반'},
    {'id': 229, 'title': '9반 - 29차시', 'date': '2026-06-18', 'class': '9반'},
    {'id': 230, 'title': '9반 - 30차시', 'date': '2026-06-19', 'class': '9반'},
    {'id': 231, 'title': '9반 - 31차시', 'date': '2026-06-24', 'class': '9반'},
    {'id': 232, 'title': '9반 - 32차시', 'date': '2026-06-25', 'class': '9반'},
    {'id': 233, 'title': '9반 - 33차시', 'date': '2026-06-26', 'class': '9반'},
    {'id': 234, 'title': '9반 - 34차시', 'date': '2026-07-01', 'class': '9반'},
    {'id': 235, 'title': '9반 - 35차시', 'date': '2026-07-02', 'class': '9반'},
    {'id': 236, 'title': '9반 - 36차시', 'date': '2026-07-03', 'class': '9반'},
    {'id': 237, 'title': '9반 - 37차시', 'date': '2026-07-08', 'class': '9반'},
    {'id': 238, 'title': '9반 - 38차시', 'date': '2026-07-09', 'class': '9반'},
    {'id': 239, 'title': '9반 - 39차시', 'date': '2026-07-10', 'class': '9반'},
    # 10반 (월화목)
    {'id': 301, 'title': '10반 - 1차시', 'date': '2026-04-13', 'class': '10반'},
    {'id': 302, 'title': '10반 - 2차시', 'date': '2026-04-14', 'class': '10반'},
    {'id': 303, 'title': '10반 - 3차시', 'date': '2026-04-16', 'class': '10반'},
    {'id': 304, 'title': '10반 - 4차시', 'date': '2026-04-20', 'class': '10반'},
    {'id': 305, 'title': '10반 - 5차시', 'date': '2026-04-21', 'class': '10반'},
    {'id': 306, 'title': '10반 - 6차시', 'date': '2026-04-23', 'class': '10반'},
    {'id': 307, 'title': '10반 - 7차시', 'date': '2026-04-27', 'class': '10반'},
    {'id': 308, 'title': '10반 - 8차시', 'date': '2026-04-28', 'class': '10반'},
    {'id': 309, 'title': '10반 - 9차시', 'date': '2026-04-30', 'class': '10반'},
    {'id': 310, 'title': '10반 - 10차시', 'date': '2026-05-04', 'class': '10반'},
    {'id': 311, 'title': '10반 - 11차시', 'date': '2026-05-06', 'class': '10반'},
    {'id': 312, 'title': '10반 - 12차시', 'date': '2026-05-07', 'class': '10반'},
    {'id': 313, 'title': '10반 - 13차시', 'date': '2026-05-11', 'class': '10반'},
    {'id': 314, 'title': '10반 - 14차시', 'date': '2026-05-12', 'class': '10반'},
    {'id': 315, 'title': '10반 - 15차시', 'date': '2026-05-14', 'class': '10반'},
    {'id': 316, 'title': '10반 - 16차시', 'date': '2026-05-18', 'class': '10반'},
    {'id': 317, 'title': '10반 - 17차시', 'date': '2026-05-19', 'class': '10반'},
    {'id': 318, 'title': '10반 - 18차시', 'date': '2026-05-21', 'class': '10반'},
    {'id': 319, 'title': '10반 - 19차시', 'date': '2026-05-25', 'class': '10반'},
    {'id': 320, 'title': '10반 - 20차시', 'date': '2026-05-26', 'class': '10반'},
    {'id': 321, 'title': '10반 - 21차시', 'date': '2026-05-28', 'class': '10반'},
    {'id': 322, 'title': '10반 - 22차시', 'date': '2026-06-01', 'class': '10반'},
    {'id': 323, 'title': '10반 - 23차시', 'date': '2026-06-02', 'class': '10반'},
    {'id': 324, 'title': '10반 - 24차시', 'date': '2026-06-04', 'class': '10반'},
    {'id': 325, 'title': '10반 - 25차시', 'date': '2026-06-08', 'class': '10반'},
    {'id': 326, 'title': '10반 - 26차시', 'date': '2026-06-09', 'class': '10반'},
    {'id': 327, 'title': '10반 - 27차시', 'date': '2026-06-11', 'class': '10반'},
    {'id': 328, 'title': '10반 - 28차시', 'date': '2026-06-15', 'class': '10반'},
    {'id': 329, 'title': '10반 - 29차시', 'date': '2026-06-16', 'class': '10반'},
    {'id': 330, 'title': '10반 - 30차시', 'date': '2026-06-18', 'class': '10반'},
    {'id': 331, 'title': '10반 - 31차시', 'date': '2026-06-22', 'class': '10반'},
    {'id': 332, 'title': '10반 - 32차시', 'date': '2026-06-23', 'class': '10반'},
    {'id': 333, 'title': '10반 - 33차시', 'date': '2026-06-25', 'class': '10반'},
    {'id': 334, 'title': '10반 - 34차시', 'date': '2026-06-29', 'class': '10반'},
    {'id': 335, 'title': '10반 - 35차시', 'date': '2026-06-30', 'class': '10반'},
    {'id': 336, 'title': '10반 - 36차시', 'date': '2026-07-02', 'class': '10반'},
    {'id': 337, 'title': '10반 - 37차시', 'date': '2026-07-06', 'class': '10반'},
    {'id': 338, 'title': '10반 - 38차시', 'date': '2026-07-07', 'class': '10반'},
    {'id': 339, 'title': '10반 - 39차시', 'date': '2026-07-09', 'class': '10반'},
    # 11반 (월수금)
    {'id': 401, 'title': '11반 - 1차시', 'date': '2026-04-13', 'class': '11반'},
    {'id': 402, 'title': '11반 - 2차시', 'date': '2026-04-15', 'class': '11반'},
    {'id': 403, 'title': '11반 - 3차시', 'date': '2026-04-17', 'class': '11반'},
    {'id': 404, 'title': '11반 - 4차시', 'date': '2026-04-20', 'class': '11반'},
    {'id': 405, 'title': '11반 - 5차시', 'date': '2026-04-22', 'class': '11반'},
    {'id': 406, 'title': '11반 - 6차시', 'date': '2026-04-24', 'class': '11반'},
    {'id': 407, 'title': '11반 - 7차시', 'date': '2026-04-27', 'class': '11반'},
    {'id': 408, 'title': '11반 - 8차시', 'date': '2026-04-29', 'class': '11반'},
    {'id': 409, 'title': '11반 - 9차시', 'date': '2026-05-01', 'class': '11반'},
    {'id': 410, 'title': '11반 - 10차시', 'date': '2026-05-04', 'class': '11반'},
    {'id': 411, 'title': '11반 - 11차시', 'date': '2026-05-06', 'class': '11반'},
    {'id': 412, 'title': '11반 - 12차시', 'date': '2026-05-08', 'class': '11반'},
    {'id': 413, 'title': '11반 - 13차시', 'date': '2026-05-11', 'class': '11반'},
    {'id': 414, 'title': '11반 - 14차시', 'date': '2026-05-13', 'class': '11반'},
    {'id': 415, 'title': '11반 - 15차시', 'date': '2026-05-15', 'class': '11반'},
    {'id': 416, 'title': '11반 - 16차시', 'date': '2026-05-18', 'class': '11반'},
    {'id': 417, 'title': '11반 - 17차시', 'date': '2026-05-20', 'class': '11반'},
    {'id': 418, 'title': '11반 - 18차시', 'date': '2026-05-22', 'class': '11반'},
    {'id': 419, 'title': '11반 - 19차시', 'date': '2026-05-25', 'class': '11반'},
    {'id': 420, 'title': '11반 - 20차시', 'date': '2026-05-27', 'class': '11반'},
    {'id': 421, 'title': '11반 - 21차시', 'date': '2026-05-29', 'class': '11반'},
    {'id': 422, 'title': '11반 - 22차시', 'date': '2026-06-01', 'class': '11반'},
    {'id': 423, 'title': '11반 - 23차시', 'date': '2026-06-03', 'class': '11반'},
    {'id': 424, 'title': '11반 - 24차시', 'date': '2026-06-05', 'class': '11반'},
    {'id': 425, 'title': '11반 - 25차시', 'date': '2026-06-08', 'class': '11반'},
    {'id': 426, 'title': '11반 - 26차시', 'date': '2026-06-10', 'class': '11반'},
    {'id': 427, 'title': '11반 - 27차시', 'date': '2026-06-12', 'class': '11반'},
    {'id': 428, 'title': '11반 - 28차시', 'date': '2026-06-15', 'class': '11반'},
    {'id': 429, 'title': '11반 - 29차시', 'date': '2026-06-17', 'class': '11반'},
    {'id': 430, 'title': '11반 - 30차시', 'date': '2026-06-19', 'class': '11반'},
    {'id': 431, 'title': '11반 - 31차시', 'date': '2026-06-22', 'class': '11반'},
    {'id': 432, 'title': '11반 - 32차시', 'date': '2026-06-24', 'class': '11반'},
    {'id': 433, 'title': '11반 - 33차시', 'date': '2026-06-26', 'class': '11반'},
    {'id': 434, 'title': '11반 - 34차시', 'date': '2026-06-29', 'class': '11반'},
    {'id': 435, 'title': '11반 - 35차시', 'date': '2026-07-01', 'class': '11반'},
    {'id': 436, 'title': '11반 - 36차시', 'date': '2026-07-03', 'class': '11반'},
    {'id': 437, 'title': '11반 - 37차시', 'date': '2026-07-06', 'class': '11반'},
    {'id': 438, 'title': '11반 - 38차시', 'date': '2026-07-08', 'class': '11반'},
    {'id': 439, 'title': '11반 - 39차시', 'date': '2026-07-10', 'class': '11반'},
    # 12반 (월화수)
    {'id': 501, 'title': '12반 - 1차시', 'date': '2026-04-13', 'class': '12반'},
    {'id': 502, 'title': '12반 - 2차시', 'date': '2026-04-14', 'class': '12반'},
    {'id': 503, 'title': '12반 - 3차시', 'date': '2026-04-15', 'class': '12반'},
    {'id': 504, 'title': '12반 - 4차시', 'date': '2026-04-20', 'class': '12반'},
    {'id': 505, 'title': '12반 - 5차시', 'date': '2026-04-21', 'class': '12반'},
    {'id': 506, 'title': '12반 - 6차시', 'date': '2026-04-22', 'class': '12반'},
    {'id': 507, 'title': '12반 - 7차시', 'date': '2026-04-27', 'class': '12반'},
    {'id': 508, 'title': '12반 - 8차시', 'date': '2026-04-28', 'class': '12반'},
    {'id': 509, 'title': '12반 - 9차시', 'date': '2026-04-29', 'class': '12반'},
    {'id': 510, 'title': '12반 - 10차시', 'date': '2026-05-04', 'class': '12반'},
    {'id': 511, 'title': '12반 - 11차시', 'date': '2026-05-06', 'class': '12반'},
    {'id': 512, 'title': '12반 - 12차시', 'date': '2026-05-07', 'class': '12반'},
    {'id': 513, 'title': '12반 - 13차시', 'date': '2026-05-11', 'class': '12반'},
    {'id': 514, 'title': '12반 - 14차시', 'date': '2026-05-12', 'class': '12반'},
    {'id': 515, 'title': '12반 - 15차시', 'date': '2026-05-13', 'class': '12반'},
    {'id': 516, 'title': '12반 - 16차시', 'date': '2026-05-18', 'class': '12반'},
    {'id': 517, 'title': '12반 - 17차시', 'date': '2026-05-19', 'class': '12반'},
    {'id': 518, 'title': '12반 - 18차시', 'date': '2026-05-20', 'class': '12반'},
    {'id': 519, 'title': '12반 - 19차시', 'date': '2026-05-25', 'class': '12반'},
    {'id': 520, 'title': '12반 - 20차시', 'date': '2026-05-26', 'class': '12반'},
    {'id': 521, 'title': '12반 - 21차시', 'date': '2026-05-27', 'class': '12반'},
    {'id': 522, 'title': '12반 - 22차시', 'date': '2026-06-01', 'class': '12반'},
    {'id': 523, 'title': '12반 - 23차시', 'date': '2026-06-02', 'class': '12반'},
    {'id': 524, 'title': '12반 - 24차시', 'date': '2026-06-03', 'class': '12반'},
    {'id': 525, 'title': '12반 - 25차시', 'date': '2026-06-08', 'class': '12반'},
    {'id': 526, 'title': '12반 - 26차시', 'date': '2026-06-09', 'class': '12반'},
    {'id': 527, 'title': '12반 - 27차시', 'date': '2026-06-10', 'class': '12반'},
    {'id': 528, 'title': '12반 - 28차시', 'date': '2026-06-15', 'class': '12반'},
    {'id': 529, 'title': '12반 - 29차시', 'date': '2026-06-16', 'class': '12반'},
    {'id': 530, 'title': '12반 - 30차시', 'date': '2026-06-17', 'class': '12반'},
    {'id': 531, 'title': '12반 - 31차시', 'date': '2026-06-22', 'class': '12반'},
    {'id': 532, 'title': '12반 - 32차시', 'date': '2026-06-23', 'class': '12반'},
    {'id': 533, 'title': '12반 - 33차시', 'date': '2026-06-24', 'class': '12반'},
    {'id': 534, 'title': '12반 - 34차시', 'date': '2026-06-29', 'class': '12반'},
    {'id': 535, 'title': '12반 - 35차시', 'date': '2026-06-30', 'class': '12반'},
    {'id': 536, 'title': '12반 - 36차시', 'date': '2026-07-01', 'class': '12반'},
    {'id': 537, 'title': '12반 - 37차시', 'date': '2026-07-06', 'class': '12반'},
    {'id': 538, 'title': '12반 - 38차시', 'date': '2026-07-07', 'class': '12반'},
    {'id': 539, 'title': '12반 - 39차시', 'date': '2026-07-08', 'class': '12반'},
    # 13반 (월화목)
    {'id': 601, 'title': '13반 - 1차시', 'date': '2026-04-13', 'class': '13반'},
    {'id': 602, 'title': '13반 - 2차시', 'date': '2026-04-14', 'class': '13반'},
    {'id': 603, 'title': '13반 - 3차시', 'date': '2026-04-16', 'class': '13반'},
    {'id': 604, 'title': '13반 - 4차시', 'date': '2026-04-20', 'class': '13반'},
    {'id': 605, 'title': '13반 - 5차시', 'date': '2026-04-21', 'class': '13반'},
    {'id': 606, 'title': '13반 - 6차시', 'date': '2026-04-23', 'class': '13반'},
    {'id': 607, 'title': '13반 - 7차시', 'date': '2026-04-27', 'class': '13반'},
    {'id': 608, 'title': '13반 - 8차시', 'date': '2026-04-28', 'class': '13반'},
    {'id': 609, 'title': '13반 - 9차시', 'date': '2026-04-30', 'class': '13반'},
    {'id': 610, 'title': '13반 - 10차시', 'date': '2026-05-04', 'class': '13반'},
    {'id': 611, 'title': '13반 - 11차시', 'date': '2026-05-06', 'class': '13반'},
    {'id': 612, 'title': '13반 - 12차시', 'date': '2026-05-07', 'class': '13반'},
    {'id': 613, 'title': '13반 - 13차시', 'date': '2026-05-11', 'class': '13반'},
    {'id': 614, 'title': '13반 - 14차시', 'date': '2026-05-12', 'class': '13반'},
    {'id': 615, 'title': '13반 - 15차시', 'date': '2026-05-14', 'class': '13반'},
    {'id': 616, 'title': '13반 - 16차시', 'date': '2026-05-18', 'class': '13반'},
    {'id': 617, 'title': '13반 - 17차시', 'date': '2026-05-19', 'class': '13반'},
    {'id': 618, 'title': '13반 - 18차시', 'date': '2026-05-21', 'class': '13반'},
    {'id': 619, 'title': '13반 - 19차시', 'date': '2026-05-25', 'class': '13반'},
    {'id': 620, 'title': '13반 - 20차시', 'date': '2026-05-26', 'class': '13반'},
    {'id': 621, 'title': '13반 - 21차시', 'date': '2026-05-28', 'class': '13반'},
    {'id': 622, 'title': '13반 - 22차시', 'date': '2026-06-01', 'class': '13반'},
    {'id': 623, 'title': '13반 - 23차시', 'date': '2026-06-02', 'class': '13반'},
    {'id': 624, 'title': '13반 - 24차시', 'date': '2026-06-04', 'class': '13반'},
    {'id': 625, 'title': '13반 - 25차시', 'date': '2026-06-08', 'class': '13반'},
    {'id': 626, 'title': '13반 - 26차시', 'date': '2026-06-09', 'class': '13반'},
    {'id': 627, 'title': '13반 - 27차시', 'date': '2026-06-11', 'class': '13반'},
    {'id': 628, 'title': '13반 - 28차시', 'date': '2026-06-15', 'class': '13반'},
    {'id': 629, 'title': '13반 - 29차시', 'date': '2026-06-16', 'class': '13반'},
    {'id': 630, 'title': '13반 - 30차시', 'date': '2026-06-18', 'class': '13반'},
    {'id': 631, 'title': '13반 - 31차시', 'date': '2026-06-22', 'class': '13반'},
    {'id': 632, 'title': '13반 - 32차시', 'date': '2026-06-23', 'class': '13반'},
    {'id': 633, 'title': '13반 - 33차시', 'date': '2026-06-25', 'class': '13반'},
    {'id': 634, 'title': '13반 - 34차시', 'date': '2026-06-29', 'class': '13반'},
    {'id': 635, 'title': '13반 - 35차시', 'date': '2026-06-30', 'class': '13반'},
    {'id': 636, 'title': '13반 - 36차시', 'date': '2026-07-02', 'class': '13반'},
    {'id': 637, 'title': '13반 - 37차시', 'date': '2026-07-06', 'class': '13반'},
    {'id': 638, 'title': '13반 - 38차시', 'date': '2026-07-07', 'class': '13반'},
    {'id': 639, 'title': '13반 - 39차시', 'date': '2026-07-09', 'class': '13반'},
]
# ===== 2학기 (1반~5반) 자동 생성: 2026-08-18 ~ 2026-12-21 =====
from datetime import date, timedelta

def build_semester2():
    start = date(2026, 8, 18)
    end   = date(2026, 12, 21)
    # 요일: 월=0, 화=1, 수=2, 목=3, 금=4
    classes = {
        '1반': {'days': [1, 3, 4], 'base': 1000},  # 화목금
        '2반': {'days': [0, 1, 4], 'base': 2000},  # 월화금
        '3반': {'days': [0, 1, 2], 'base': 3000},  # 월화수
        '4반': {'days': [0, 2, 3], 'base': 4000},  # 월수목
        '5반': {'days': [0, 2, 3], 'base': 5000},  # 월수목
    }
    # 1학년 휴업일·수업결손일 (차시에서 제외)
    skip = {
        date(2026, 9, 2), date(2026, 9, 24), date(2026, 9, 25),
        date(2026, 10, 5), date(2026, 10, 9),
        date(2026, 10, 13), date(2026, 10, 14), date(2026, 10, 15),
        date(2026, 10, 20),
        date(2026, 10, 28), date(2026, 10, 29), date(2026, 10, 30),
        date(2026, 11, 18), date(2026, 11, 19),
        date(2026, 12, 15), date(2026, 12, 16), date(2026, 12, 17),
    }
    result = []
    for cname, info in classes.items():
        n = 0
        d = start
        while d <= end:
            if d.weekday() in info['days'] and d not in skip:
                n += 1
                result.append({
                    'id': info['base'] + n,
                    'title': f'{cname} - {n}차시',
                    'date': d.strftime('%Y-%m-%d'),
                    'class': cname,
                })
            d += timedelta(days=1)
    return result

LESSONS = build_semester2() + LESSONS

# ===== 학생정보 검증 =====
import re as _re

def validate_student(lesson, student_id, student_num, student_name):
    if not _re.fullmatch(r'\d{5}', student_id):
        return '학번은 숫자 5자리로 입력해주세요. (예: 10113)'
    if not student_num.isdigit() or not (1 <= int(student_num) <= 32):
        return '번호는 1~32 사이 숫자로 입력해주세요.'
    if int(student_id[3:5]) != int(student_num):
        return f'학번 뒤 2자리({student_id[3:5]})와 번호({student_num})가 일치하지 않습니다.'
    class_num = int(_re.sub(r'[^0-9]', '', lesson['class']))
    if int(student_id[1:3]) != class_num:
        return f'학번의 반 번호({student_id[1:3]})가 이 수업({lesson["class"]})과 일치하지 않습니다.'
    if len(student_name.strip()) < 2:
        return '이름을 정확히 입력해주세요.'
    return None


def index(request):
    # 활성 퀴즈가 있는 차시 번호 집합
    active_chapters = set(
        QuizSet.objects.filter(is_active=True).values_list('chapter_num', flat=True)
    )
    lessons_by_class = OrderedDict()
    for lesson in LESSONS:
        c = lesson['class']
        if c not in lessons_by_class:
            lessons_by_class[c] = []
        entry = dict(lesson)
        entry['has_quiz'] = (lesson['id'] % 100) in active_chapters
        lessons_by_class[c].append(entry)
    return render(request, 'feedback/index.html', {'lessons_by_class': lessons_by_class})

def feedback_create(request, lesson_id):
    lesson = next((l for l in LESSONS if l['id'] == lesson_id), None)
    if not lesson:
        return redirect('index')

    if request.method == 'POST':
        student_id   = request.POST['student_id'].strip()
        student_num  = request.POST['student_num'].strip()
        student_name = request.POST['student_name'].strip()
        summary      = request.POST['summary'].strip()
        problem      = request.POST['problem'].strip()
        career       = request.POST['career'].strip()
        deeplearn    = request.POST['deeplearn'].strip()
        peer         = request.POST['peer'].strip()
        pages        = request.POST.get('pages', '').strip()

        # 학생정보 검증
        v_error = validate_student(lesson, student_id, student_num, student_name)
        if v_error:
            return render(request, 'feedback/create.html', {
                'lesson': lesson,
                'error': v_error,
                'prev': request.POST,
                'is_edit': False,
            })

        # 빈 칸 서버측 검증
        if not all([student_id, student_num, student_name,
                    summary, problem, career, deeplearn, peer, pages]):
            return render(request, 'feedback/create.html', {
                'lesson': lesson,
                'error': '모든 항목을 입력해주세요!',
                'prev': request.POST,
                'is_edit': False,
            })

        # ── 반 검증: 학번 앞 3자리와 수업 반이 일치하는지 확인 ──
        if student_id in _VALID_IDS:
            student_class_code = student_id[:3]
            lesson_class_code  = _LESSON_CLASS_CODE.get(lesson_id // 100)
            if lesson_class_code and student_class_code != lesson_class_code:
                # 올바른 차시 계산 (같은 차시, 본인 반)
                chapter_num    = lesson_id % 100
                correct_prefix = next(
                    (k for k, v in _LESSON_CLASS_CODE.items() if v == student_class_code), None
                )
                correct_lesson_id = (correct_prefix * 100 + chapter_num) if correct_prefix else None
                return render(request, 'feedback/create.html', {
                    'lesson': lesson,
                    'class_error': True,
                    'student_class_name': _CLASS_CODE_NAME.get(student_class_code, ''),
                    'lesson_class_name':  _CLASS_CODE_NAME.get(lesson_class_code, ''),
                    'correct_lesson_id':  correct_lesson_id,
                    'chapter_num': chapter_num,
                    'prev': request.POST,
                    'is_edit': False,
                })

        # 최소 글자수 검증
        if any(len(x) < 2 for x in [summary, problem, career, deeplearn, peer]):
            return render(request, 'feedback/create.html', {
                'lesson': lesson,
                'error': '각 항목을 좀 더 자세히 입력해주세요! (최소 2자 이상)',
                'prev': request.POST,
                'is_edit': False,
            })

        already = False
        try:
            sheet = get_sheet()
            records = sheet.get_all_values()
            for row in records[1:]:
                # 실제 시트 레이아웃: [1]=수업명, [2]=학번
                if len(row) >= 3 and row[1] == lesson['title'] and row[2] == student_id:
                    already = True
                    break
        except Exception as e:
            print(f"중복 확인 오류: {e}")

        if not already:
            def save_to_sheet():
                try:
                    sheet = get_sheet()
                    sheet.append_row([
                        datetime.now().strftime('%Y-%m-%d %H:%M'),
                        lesson['title'],
                        student_id,    # C[2]: 학번
                        student_num,   # D[3]: 번호
                        student_name,  # E[4]: 이름
                        summary,       # F[5]: 핵심개념
                        problem,       # G[6]: 문제해결
                        career,        # H[7]: 진로연결
                        deeplearn,     # I[8]: 심화학습
                        peer,          # J[9]: 칭찬
                        pages,         # K[10]: 오늘 배운 교과서 페이지
                    ])
                except Exception as e:
                    print(f"구글 시트 저장 오류: {e}")
            threading.Thread(target=save_to_sheet).start()

        return render(request, 'feedback/done.html', {
            'lesson': lesson,
            'already': already,
        })

    return render(request, 'feedback/create.html', {
        'lesson': lesson,
        'prev': {},
        'is_edit': False,
        'error': None,
    })


def feedback_edit(request, lesson_id, student_id):
    lesson = next((l for l in LESSONS if l['id'] == lesson_id), None)
    if not lesson:
        return redirect('index')

    # 기존 데이터 불러오기
    existing = {}
    row_index = None
    try:
        sheet = get_sheet()
        records = sheet.get_all_values()
        for i, row in enumerate(records[1:], start=2):
            # 실제 시트: [1]=수업명, [2]=학번
            if len(row) >= 3 and row[1] == lesson['title'] and row[2] == student_id:
                existing = {
                    'student_id':   row[2],
                    'student_num':  row[3],
                    'student_name': row[4] if len(row) > 4 else '',
                    'summary':      row[5] if len(row) > 5 else '',
                    'problem':      row[6] if len(row) > 6 else '',
                    'career':       row[7] if len(row) > 7 else '',
                    'deeplearn':    row[8] if len(row) > 8 else '',
                    'peer':         row[9] if len(row) > 9 else '',
                    'pages':        row[10] if len(row) > 10 else '',
                }
                row_index = i
                break
    except Exception as e:
        print(f"데이터 불러오기 오류: {e}")

    if not existing:
        return redirect('index')

    if request.method == 'POST':
        summary   = request.POST['summary'].strip()
        problem   = request.POST['problem'].strip()
        career    = request.POST['career'].strip()
        deeplearn = request.POST['deeplearn'].strip()
        peer      = request.POST['peer'].strip()
        pages     = request.POST.get('pages', '').strip()

        if any(len(x) < 2 for x in [summary, problem, career, deeplearn, peer]) or not pages:
            return render(request, 'feedback/create.html', {
                'lesson': lesson,
                'error': '각 항목을 좀 더 자세히 입력해주세요!',
                'prev': request.POST,
                'is_edit': True,
            })

        # 구글 시트 해당 행 수정
        def update_sheet():
            try:
                sheet = get_sheet()
                # 실제 시트: 핵심개념=F[5], 문제해결=G[6], ..., 칭찬=J[9], 페이지=K[10]
                sheet.update(f'F{row_index}:K{row_index}', [[
                    summary, problem, career, deeplearn, peer, pages
                ]])
                # A열 수정시간 업데이트
                sheet.update(f'A{row_index}', [[
                    datetime.now().strftime('%Y-%m-%d %H:%M') + ' (수정)'
                ]])
            except Exception as e:
                print(f"수정 오류: {e}")
        threading.Thread(target=update_sheet).start()

        return render(request, 'feedback/done.html', {
            'lesson': lesson,
            'already': False,
            'is_edit': True,
        })

    return render(request, 'feedback/create.html', {
        'lesson': lesson,
        'prev': existing,
        'is_edit': True,
        'error': None,
    })

def lesson_result(request, lesson_id):
    lesson = next((l for l in LESSONS if l['id'] == lesson_id), None)
    if not lesson:
        return redirect('index')

    student_id = request.GET.get('student_id', '').strip()
    record = None
    error  = None

    if student_id:
        try:
            sheet = get_sheet()
            records = sheet.get_all_values()
            for row in records[1:]:
                # 실제 시트: [1]=수업명, [2]=학번
                if len(row) >= 3 and row[1] == lesson['title'] and row[2] == student_id:
                    record = {
                        'student_id':   row[2],
                        'student_num':  row[3],
                        'student_name': row[4] if len(row) > 4 else '',
                        'summary':      row[5] if len(row) > 5 else '',
                        'problem':      row[6] if len(row) > 6 else '',
                        'career':       row[7] if len(row) > 7 else '',
                        'deeplearn':    row[8] if len(row) > 8 else '',
                        'peer':         row[9] if len(row) > 9 else '',
                        'pages':        row[10] if len(row) > 10 else '',
                    }
                    break
            if not record:
                error = "해당 학번의 제출 기록이 없습니다."
        except Exception as e:
            error = "조회 중 오류가 발생했습니다."

    return render(request, 'feedback/result.html', {
        'lesson': lesson,
        'record': record,
        'error': error,
        'student_id': student_id,
    })

def student_summary(request, student_id):
    try:
        sheet = get_sheet()
        records = sheet.get_all_values()
        student_records = []
        student_name = ''
        for row in records[1:]:
            # 실제 시트: [2]=학번, [4]=이름
            if len(row) >= 3 and row[2] == student_id:
                student_name = row[4] if len(row) > 4 else ''
                student_records.append({
                    'date':         row[0],
                    'lesson_title': row[1],
                    'summary':      row[5] if len(row) > 5 else '',
                    'problem':      row[6] if len(row) > 6 else '',
                    'career':       row[7] if len(row) > 7 else '',
                    'deeplearn':    row[8] if len(row) > 8 else '',
                    'peer':         row[9] if len(row) > 9 else '',
                })
    except Exception as e:
        student_records = []
        student_name = ''

    if not student_records:
        return render(request, 'feedback/not_found.html')

    return render(request, 'feedback/student_summary.html', {
        'records':      student_records,
        'student_name': student_name,
        'student_id':   student_id,
        'count':        len(student_records),
    })


# ═══════════════════════════════════════════════════════════════
#  활동문제 채점 시스템  (Quiz System)
# ═══════════════════════════════════════════════════════════════

TEACHER_PASSWORD = os.environ.get('TEACHER_PASSWORD', 'info1234')


# ── 헬퍼: 이미지 리사이즈 → base64 ──────────────────────────────

def _resize_image_to_b64(image_bytes):
    """업로드 이미지를 최대 1200px JPEG(quality 70%)로 변환 후 base64 반환"""
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(image_bytes))
        if img.mode in ('RGBA', 'P', 'LA'):
            img = img.convert('RGB')
        max_px = 1200
        if max(img.size) > max_px:
            ratio = max_px / max(img.size)
            img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=70)
        return base64.b64encode(buf.getvalue()).decode('utf-8')
    except Exception as e:
        print(f"이미지 처리 오류: {e}")
        return base64.b64encode(image_bytes).decode('utf-8')


# ── 헬퍼: PDF → 텍스트 ───────────────────────────────────────────

def _extract_text_from_pdf(pdf_bytes):
    """pdfplumber로 PDF 텍스트 추출"""
    try:
        import pdfplumber
        parts = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    parts.append(t)
        return '\n\n'.join(parts)
    except Exception as e:
        print(f"PDF 추출 오류: {e}")
        return ''


# ── 헬퍼: Claude로 지도서 → 문제/정답 JSON 추출 ──────────────────

def _extract_questions_with_claude(guide_text, chapter_num):
    """지도서 텍스트를 Claude에게 보내 문제·정답 구조화"""
    api_key = os.environ.get('ANTHROPIC_API_KEY', '')
    if not api_key:
        return {'title': f'{chapter_num}차시', 'questions': []}
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        prompt = f"""다음은 정보 교과 {chapter_num}차시 교사용 지도서 내용입니다.
학생 활동문제(연습문제·탐구·확인문제 등)와 그 모범답안을 모두 추출해 주세요.

지도서 내용:
{guide_text[:8000]}

아래 JSON 형식으로만 응답하세요 (설명 없이):
{{
  "title": "이 차시 학습 주제 제목",
  "questions": [
    {{
      "number": 1,
      "content": "학생 교과서에 나오는 문제 전문",
      "model_answer": "교사 지도서 모범답안(상세히)",
      "score": 10
    }}
  ]
}}
문제가 없으면 questions 를 빈 배열로 반환하세요."""
        msg = client.messages.create(
            model='claude-opus-4-6',
            max_tokens=4096,
            messages=[{'role': 'user', 'content': prompt}],
        )
        raw = msg.content[0].text
        m = re.search(r'\{[\s\S]*\}', raw)
        if m:
            return json.loads(m.group())
    except Exception as e:
        print(f"Claude 문제 추출 오류: {e}")
    return {'title': f'{chapter_num}차시', 'questions': []}


# ── 헬퍼: Claude로 학생 답안 채점 ────────────────────────────────

def _grade_with_claude(q_content, model_answer, ans_text, ans_code, ans_img_b64, max_score):
    """학생 답안을 Claude Haiku로 채점 → (score, feedback) 반환"""
    api_key = os.environ.get('ANTHROPIC_API_KEY', '')
    if not api_key:
        return None, '자동 채점 미설정 – 교사가 직접 채점합니다.'
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)

        prompt = f"""당신은 친절하고 꼼꼼한 정보 교과 교사입니다.

[문제]
{q_content}

[모범 답안]
{model_answer}

[배점] {max_score}점
"""
        if ans_text:
            prompt += f"\n[학생 텍스트 답안]\n{ans_text}\n"
        if ans_code:
            prompt += f"\n[학생 코드 답안]\n```\n{ans_code}\n```\n"
        if ans_img_b64:
            prompt += "\n[학생 사진 답안: 아래 첨부 이미지 참고]\n"

        prompt += f"""
위 답안을 채점하고 **JSON 형식으로만** 응답하세요:
{{"score": (0~{max_score} 정수), "feedback": "잘한 점과 개선할 점을 포함한 2~3문장 한국어 피드백"}}"""

        content = [{'type': 'text', 'text': prompt}]
        if ans_img_b64:
            content.append({
                'type': 'image',
                'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': ans_img_b64},
            })

        msg = client.messages.create(
            model='claude-haiku-4-5-20251001',
            max_tokens=400,
            messages=[{'role': 'user', 'content': content}],
        )
        raw = msg.content[0].text
        m = re.search(r'\{[^{}]*\}', raw)
        if m:
            r = json.loads(m.group())
            score = max(0, min(max_score, int(r.get('score', 0))))
            return score, r.get('feedback', '')
    except Exception as e:
        print(f"Claude 채점 오류: {e}")
    return None, '자동 채점 중 오류 발생 – 교사가 직접 채점합니다.'


# ── View: 교사 – 지도서 1회 업로드 ──────────────────────────────────

def guide_upload(request):
    """교사용: 지도서 등록.
    - 텍스트 붙여넣기: 활동문제(quiz_generate) 채점용. 기존 방식 그대로.
    - PDF 업로드(학기 전체): 방탈출 전용. 페이지별로 정리해서 구글시트에 저장,
      학생이 적어낸 '오늘 배운 페이지'로 자동 매칭됨. DB를 거치지 않아
      Render 재시작에도 안전함."""
    error = success = None
    guides = GuideBook.objects.all().order_by('-uploaded_at')

    if request.method == 'POST':
        pw = request.POST.get('password', '')
        if pw != TEACHER_PASSWORD:
            error = '비밀번호가 올바르지 않습니다.'
        elif request.POST.get('form_type') == 'pdf':
            pdf_file = request.FILES.get('guide_pdf')
            offset_raw = request.POST.get('page_offset', '0').strip()
            name = request.POST.get('pdf_name', '').strip() or '학기 전체 지도서'
            if _GUIDE_PDF_IMPORT_PROGRESS['running']:
                error = '이미 지도서 PDF를 처리 중입니다. 완료 후 다시 시도해주세요.'
            elif not pdf_file:
                error = 'PDF 파일을 선택해주세요.'
            elif pdf_file.size > _GUIDE_PDF_MAX_BYTES:
                error = (f'파일이 너무 큽니다({pdf_file.size / 1024 / 1024:.0f}MB). '
                         f'무료 서버 메모리 한도 때문에 {_GUIDE_PDF_MAX_BYTES // 1024 // 1024}MB 이하로 '
                         '단원별로 나눠서 올려주세요. 여러 번 올리면 이어서 쌓입니다.')
            else:
                try:
                    page_offset = int(offset_raw) if offset_raw else 0
                except ValueError:
                    page_offset = 0
                try:
                    pdf_bytes = pdf_file.read()
                    # 스레드가 시작되기 전에 바로 '처리 중'으로 표시해서, 버튼을 두 번 눌러도
                    # 같은 작업이 중복 실행되지 않도록 함
                    _GUIDE_PDF_IMPORT_PROGRESS.update(
                        {'running': True, 'done': 0, 'total': 0, 'name': name, 'error': '',
                         'saved': 0, 'finished_at': ''})
                    threading.Thread(
                        target=_import_guide_pdf_background,
                        args=(pdf_bytes, page_offset, name),
                        daemon=True,
                    ).start()
                    success = f'✓ [{name}] 업로드 접수! 페이지별로 정리 중입니다. 이 화면은 처리가 끝날 때까지 5초마다 자동으로 새로고침됩니다.'
                except Exception as e:
                    _GUIDE_PDF_IMPORT_PROGRESS['running'] = False
                    error = f'업로드 중 오류: {e}'
            # 업로드 결과를 담아 일반 화면(GET)으로 넘김. 이렇게 하지 않으면
            # 결과 화면에서 F5를 누를 때마다 브라우저가 PDF를 다시 보내 처리가 처음부터 재시작됨.
            from urllib.parse import urlencode
            params = {'err': error} if error else {'msg': success}
            return redirect('/guide/upload/?' + urlencode(params))
        else:
            name        = request.POST.get('guide_name', '').strip() or '정보 교과 지도서'
            manual_text = request.POST.get('manual_text', '').strip()

            if not manual_text:
                error = '지도서 내용을 입력해주세요.'
            elif len(manual_text) < 50:
                error = '내용이 너무 짧습니다. 지도서 내용을 더 많이 입력해주세요.'
            else:
                try:
                    gb = GuideBook.objects.create(
                        name=name,
                        full_text=manual_text,
                        page_count=0,
                    )
                    success = f'✓ 지도서 [{gb.name}] 저장 완료! ({len(manual_text):,}자)'
                    guides = GuideBook.objects.all().order_by('-uploaded_at')
                except Exception as e:
                    error = f'저장 중 오류: {e}'

    if request.method == 'GET':
        error = request.GET.get('err') or None
        success = request.GET.get('msg') or None

    pdf_pages_count = len(_guide_pages_load_all())

    return render(request, 'feedback/guide_upload.html', {
        'error': error, 'success': success, 'guides': guides,
        'pdf_progress': dict(_GUIDE_PDF_IMPORT_PROGRESS),
        'pdf_pages_count': pdf_pages_count,
    })


# ── View: 교사 – 범위 설정 → 문제 생성 ──────────────────────────────

def quiz_toggle_active(request, quizset_id):
    """교사용: 특정 차시 QuizSet의 활성/비활성 전환.
    방탈출용으로만 등록(실제 활동문제 0개)한 차시를 학생 '문제풀기' 화면에서
    숨기고 싶을 때 사용. 방탈출 쪽 로직은 is_active와 무관하게 동작하므로 영향 없음."""
    if request.method == 'POST':
        pw = request.POST.get('password', '')
        if pw == TEACHER_PASSWORD:
            qs = QuizSet.objects.filter(id=quizset_id).first()
            if qs:
                qs.is_active = not qs.is_active
                qs.save(update_fields=['is_active'])
    return redirect('quiz_generate')


def quiz_generate(request):
    """교사용: 저장된 지도서에서 교과서 범위를 지정해 문제 생성"""
    error = success = None
    guides   = GuideBook.objects.all().order_by('-uploaded_at')
    existing = QuizSet.objects.all().order_by('chapter_num')

    if request.method == 'POST':
        pw = request.POST.get('password', '')
        if pw != TEACHER_PASSWORD:
            error = '비밀번호가 올바르지 않습니다.'
        else:
            guide_id    = request.POST.get('guide_id', '').strip()
            chapter_raw = request.POST.get('chapter_num', '').strip()
            topic       = request.POST.get('range_topic', '').strip()
            pages       = request.POST.get('range_pages', '').strip()
            extra_text  = request.POST.get('extra_text', '').strip()
            q_count     = request.POST.get('q_count', '3').strip()
            q_type      = request.POST.get('q_type', '혼합').strip()

            if not chapter_raw:
                error = '차시 번호를 입력해주세요.'
            elif not topic:
                error = '교과서 범위(주제/단원명)를 입력해주세요.'
            else:
                try:
                    chapter_num = int(chapter_raw)
                    n_questions = max(1, min(10, int(q_count)))

                    # 범위 텍스트 추출
                    range_text = ''
                    guide = None
                    if guide_id:
                        try:
                            guide = GuideBook.objects.get(id=int(guide_id))
                            full = guide.full_text
                            # 페이지 범위 파싱 (예: "45-62" 또는 "45")
                            if pages:
                                p_parts = pages.replace('~', '-').split('-')
                                try:
                                    p_start = int(p_parts[0]) - 1
                                    p_end   = int(p_parts[-1]) if len(p_parts) > 1 else p_start + 30
                                except Exception:
                                    p_start, p_end = 0, 999
                                # 텍스트를 페이지 단위로 분할 (\f 또는 단순 균등 분할)
                                pages_split = full.split('\f')
                                if len(pages_split) > 3:
                                    range_text = '\n'.join(pages_split[p_start:p_end])
                                else:
                                    # 균등 분할 추정
                                    total_chars = len(full)
                                    if guide.page_count > 0:
                                        cpp = total_chars // guide.page_count
                                        range_text = full[p_start * cpp : p_end * cpp]
                                    else:
                                        range_text = full
                            else:
                                # 주제 키워드로 관련 구간 추출 (전후 5000자)
                                idx = full.find(topic[:10])
                                if idx >= 0:
                                    range_text = full[max(0, idx-500) : idx+8000]
                                else:
                                    range_text = full[:12000]
                        except GuideBook.DoesNotExist:
                            range_text = ''

                    # extra_text 보완
                    if extra_text:
                        range_text = (range_text + '\n\n' + extra_text).strip()

                    if len(range_text) < 30 and not extra_text:
                        error = '지도서를 선택하거나 교과서 내용을 직접 입력해주세요.'
                    else:
                        result = _generate_questions_with_claude(
                            range_text, chapter_num, topic, n_questions, q_type
                        )
                        qs, created = QuizSet.objects.update_or_create(
                            chapter_num=chapter_num,
                            defaults={
                                'guidebook':   guide,
                                'title':       result.get('title', f'{chapter_num}차시 – {topic}'),
                                'range_topic': topic,
                                'range_pages': pages,
                                'range_text':  range_text[:5000],
                                'is_active':   True,
                            }
                        )
                        _guide_mirror_save(chapter_num, qs.title, topic, qs.range_pages, qs.range_text)
                        qs.questions.all().delete()
                        for q in result.get('questions', []):
                            Question.objects.create(
                                quizset=qs,
                                number=q.get('number', 1),
                                content=q.get('content', ''),
                                model_answer=q.get('model_answer', ''),
                                score=q.get('score', 10),
                            )
                        cnt = qs.questions.count()
                        action = '생성' if created else '재생성'
                        success = f'✓ [{qs.title}] 문제 {cnt}개 {action} 완료!'
                        existing = QuizSet.objects.all().order_by('chapter_num')
                except Exception as e:
                    error = f'문제 생성 중 오류: {e}'

    return render(request, 'feedback/quiz_generate.html', {
        'error': error, 'success': success,
        'guides': guides, 'existing': existing,
    })


def _generate_questions_with_claude(range_text, chapter_num, topic, n_questions, q_type):
    """Claude로 교과서 범위 텍스트 → 문제·정답 생성"""
    api_key = os.environ.get('ANTHROPIC_API_KEY', '')
    if not api_key:
        return {'title': f'{chapter_num}차시 – {topic}', 'questions': []}
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)

        type_guide = {
            '단답형':  '모두 단답형(짧은 답변) 문제로 만드세요.',
            '서술형':  '모두 서술형(2~4문장 설명) 문제로 만드세요.',
            '코딩':    '모두 코드 작성 또는 코드 분석 문제로 만드세요.',
            '혼합':    '단답형, 서술형, 코딩 문제를 고루 섞어 만드세요.',
        }.get(q_type, '단답형, 서술형을 고루 섞어 만드세요.')

        prompt = f"""당신은 고등학교 정보 교과 교사입니다.
아래는 교과서 [{topic}] 단원(또는 {chapter_num}차시)의 내용입니다.

--- 교과서 내용 ---
{range_text[:10000]}
---

위 내용을 바탕으로 학생 활동 문제 {n_questions}개를 만들어 주세요.
{type_guide}

요구사항:
- 교과서 내용에서 직접 출제하세요 (내용 범위를 벗어나지 마세요)
- 학생이 이해했는지 확인할 수 있는 핵심 문제로 만드세요
- 모범답안은 교사가 채점할 수 있을 만큼 상세하게 작성하세요
- 배점은 문제 난이도에 따라 5~20점 사이로 설정하세요

아래 JSON 형식으로만 응답하세요 (설명 없이):
{{
  "title": "{chapter_num}차시 – {{단원/주제 제목}}",
  "questions": [
    {{
      "number": 1,
      "type": "단답형|서술형|코딩 중 하나",
      "content": "학생에게 보여줄 문제 전문",
      "model_answer": "교사용 모범답안 (상세히)",
      "score": 10
    }}
  ]
}}"""

        msg = client.messages.create(
            model='claude-sonnet-4-20250514',
            max_tokens=4096,
            messages=[{'role': 'user', 'content': prompt}],
        )
        raw = msg.content[0].text
        m = re.search(r'\{[\s\S]*\}', raw)
        if m:
            return json.loads(m.group())
    except Exception as e:
        print(f'Claude 문제 생성 오류: {e}')
    return {'title': f'{chapter_num}차시 – {topic}', 'questions': []}


# ── View: 학생 – 문제 풀기 ────────────────────────────────────────

def quiz_solve(request, lesson_id):
    """학생용: 학번 입력 → 문제 제시 → 답안 작성"""
    lesson = next((l for l in LESSONS if l['id'] == lesson_id), None)
    if not lesson:
        return redirect('index')

    chapter_num = lesson_id % 100
    quizset = QuizSet.objects.filter(chapter_num=chapter_num, is_active=True).first()
    if not quizset or not quizset.questions.exists():
        return render(request, 'feedback/quiz_no_quiz.html', {'lesson': lesson})

    # 이미 제출했으면 결과 페이지로
    student_id = request.GET.get('student_id', '').strip()
    if student_id:
        if StudentAnswer.objects.filter(
            question__quizset=quizset, lesson_id=lesson_id, student_id=student_id
        ).exists():
            return redirect(f'/quiz/{lesson_id}/result/?student_id={student_id}')

    return render(request, 'feedback/quiz_solve.html', {
        'lesson': lesson,
        'quizset': quizset,
        'questions': quizset.questions.all(),
        'student_id': student_id,
    })


# ── View: 학생 – 답안 제출 ────────────────────────────────────────

def quiz_submit(request, lesson_id):
    """학생 답안을 저장하고 Claude 비동기 채점 시작"""
    lesson = next((l for l in LESSONS if l['id'] == lesson_id), None)
    if not lesson or request.method != 'POST':
        return redirect('index')

    chapter_num = lesson_id % 100
    quizset = QuizSet.objects.filter(chapter_num=chapter_num, is_active=True).first()
    if not quizset:
        return redirect('index')

    student_id   = request.POST.get('student_id', '').strip()
    student_num  = request.POST.get('student_num', '').strip()
    student_name = request.POST.get('student_name', '').strip()

    if not all([student_id, student_num, student_name]):
        return redirect('quiz_solve', lesson_id=lesson_id)

    # 중복 제출 방지
    if StudentAnswer.objects.filter(
        question__quizset=quizset, lesson_id=lesson_id, student_id=student_id
    ).exists():
        return redirect(f'/quiz/{lesson_id}/result/?student_id={student_id}')

    saved = []
    for q in quizset.questions.all():
        ans_text = request.POST.get(f'ans_text_{q.id}', '').strip()
        ans_code = request.POST.get(f'ans_code_{q.id}', '').strip()
        ans_img_b64 = ''
        img_file = request.FILES.get(f'ans_img_{q.id}')
        if img_file:
            try:
                ans_img_b64 = _resize_image_to_b64(img_file.read())
            except Exception as e:
                print(f"이미지 처리 오류: {e}")

        if not any([ans_text, ans_code, ans_img_b64]):
            continue  # 빈 답안 건너뜀

        sa = StudentAnswer.objects.create(
            question=q,
            lesson_id=lesson_id,
            student_id=student_id,
            student_num=student_num,
            student_name=student_name,
            answer_text=ans_text,
            answer_code=ans_code,
            answer_image=ans_img_b64,
            max_score=q.score,
        )
        saved.append(sa)

        # ── 비동기 Claude 채점 ──
        def do_grade(sa=sa, q=q):
            score, fb = _grade_with_claude(
                q.content, q.model_answer,
                sa.answer_text, sa.answer_code, sa.answer_image,
                q.score,
            )
            sa.score = score
            sa.ai_feedback = fb
            sa.save()
        threading.Thread(target=do_grade, daemon=True).start()

    return render(request, 'feedback/quiz_submitted.html', {
        'lesson': lesson,
        'quizset': quizset,
        'student_name': student_name,
        'student_id': student_id,
        'answer_count': len(saved),
    })


# ── View: 학생 – 채점 결과 조회 ───────────────────────────────────

def quiz_result(request, lesson_id):
    """학번으로 채점 결과 조회"""
    lesson = next((l for l in LESSONS if l['id'] == lesson_id), None)
    if not lesson:
        return redirect('index')

    student_id = request.GET.get('student_id', '').strip()
    if not student_id:
        # 학번 입력 폼 표시
        return render(request, 'feedback/quiz_result.html', {
            'lesson': lesson, 'need_id': True,
        })

    chapter_num = lesson_id % 100
    quizset = QuizSet.objects.filter(chapter_num=chapter_num).first()
    answers = []
    if quizset:
        answers = list(
            StudentAnswer.objects.filter(
                question__quizset=quizset,
                lesson_id=lesson_id,
                student_id=student_id,
            ).select_related('question').order_by('question__number')
        )

    if not answers:
        return render(request, 'feedback/quiz_result.html', {
            'lesson': lesson, 'not_found': True, 'student_id': student_id,
        })

    graded     = [a for a in answers if a.score is not None]
    total      = sum(a.score for a in graded)
    max_total  = sum(a.question.score for a in answers)
    all_graded = len(graded) == len(answers)

    return render(request, 'feedback/quiz_result.html', {
        'lesson': lesson,
        'quizset': quizset,
        'answers': answers,
        'student_name': answers[0].student_name,
        'student_id': student_id,
        'total': total,
        'max_total': max_total,
        'all_graded': all_graded,
        'need_id': False,
        'not_found': False,
    })


# ── View: 교사 대시보드 ───────────────────────────────────────────

def teacher_dashboard(request):
    """교사 로그인 + 퀴즈 관리 목록 + 피드백 제출 현황"""
    if request.method == 'POST':
        pw = request.POST.get('password', '')
        if pw == TEACHER_PASSWORD:
            request.session['teacher_auth'] = True
        else:
            return render(request, 'feedback/teacher_dashboard.html',
                          {'error': '비밀번호가 올바르지 않습니다.'})

    if not request.session.get('teacher_auth'):
        return render(request, 'feedback/teacher_dashboard.html', {})

    quizsets = QuizSet.objects.prefetch_related('questions').order_by('chapter_num')
    stats = []
    for qs in quizsets:
        sub = StudentAnswer.objects.filter(question__quizset=qs)
        unconfirmed = sub.filter(is_confirmed=False, score__isnull=False).count()
        pending_grade = sub.filter(score__isnull=True).count()
        total_students = sub.values('student_id', 'lesson_id').distinct().count()
        stats.append({
            'qs': qs,
            'total_students': total_students,
            'unconfirmed': unconfirmed,
            'pending_grade': pending_grade,
        })

    # ── 피드백 제출 현황 (Google Sheets 기반) ──
    feedback_stats = []
    feedback_error = None
    try:
        sheet = get_sheet()
        rows = sheet.get_all_values()
        data_rows = rows[1:] if len(rows) > 1 else []

        # 반별 × 차시별 제출자 집계
        from collections import defaultdict
        import re as _re
        # class_prefix: 1→8반, 2→9반, ...
        prefix_map = {10:'1반', 20:'2반', 30:'3반', 40:'4반', 50:'5반',
                      1:'8반', 2:'9반', 3:'10반', 4:'11반', 5:'12반', 6:'13반'}

        # 오늘 날짜 기준 지난 차시 중 반별 최근 5개 제출 현황
        today_str = datetime.now().strftime('%Y-%m-%d')

        # 반별 차시별 제출자 수
        # 실제 시트: [1]=수업명, [2]=학번
        class_lesson_students = defaultdict(lambda: defaultdict(set))
        for row in data_rows:
            if len(row) < 3:
                continue
            title          = row[1]
            student_id_val = row[2]
            if not title or not student_id_val:
                continue
            lesson_obj = _TITLE_TO_LESSON.get(title)
            if not lesson_obj:
                continue
            lid        = lesson_obj['id']
            class_name = lesson_obj['class']
            class_lesson_students[class_name][lid].add(student_id_val)

        # 반별로 최근 차시 현황 정리
        today_dt = datetime.now().date()
        for class_name in CLASS_ORDER:
            lessons_for_class = [l for l in LESSONS if l['class'] == class_name]
            # 오늘 이전 차시만 (이미 진행된 수업)
            past_lessons = [l for l in lessons_for_class
                            if l['date'] <= today_str]
            if past_lessons:
                # 최근 5차시
                recent = past_lessons[-5:]
            else:
                # 아직 수업 전인 반: 앞으로의 5차시를 미리 표시
                recent = lessons_for_class[:5]
            lesson_data = []
            for l in recent:
                submitted = len(class_lesson_students[class_name].get(l['id'], set()))
                lesson_data.append({
                    'title': l['title'],
                    'date': l['date'],
                    'submitted': submitted,
                })
            feedback_stats.append({
                'class_name': class_name,
                'lessons': lesson_data,
                'total_submitted': sum(len(v) for v in class_lesson_students[class_name].values()),
            })
    except Exception as e:
        feedback_error = f'피드백 현황 로드 오류: {e}'

    return render(request, 'feedback/teacher_dashboard.html', {
        'authenticated': True,
        'stats': stats,
        'feedback_stats': feedback_stats,
        'feedback_error': feedback_error,
    })


# ── View: 교사 – QuizSet 제출 현황 ───────────────────────────────

def teacher_quiz_detail(request, quizset_id):
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    quizset   = get_object_or_404(QuizSet, id=quizset_id)
    questions = list(quizset.questions.all())
    answers   = (StudentAnswer.objects
                 .filter(question__quizset=quizset)
                 .select_related('question')
                 .order_by('lesson_id', 'student_num'))

    # 학생별 집계
    lesson_map = {l['id']: l['title'] for l in LESSONS}
    students_by_lesson = {}
    for ans in answers:
        key = (ans.lesson_id, ans.student_id)
        lid = ans.lesson_id
        if lid not in students_by_lesson:
            students_by_lesson[lid] = {}
        if ans.student_id not in students_by_lesson[lid]:
            students_by_lesson[lid][ans.student_id] = {
                'student_num':  ans.student_num,
                'student_name': ans.student_name,
                'student_id':   ans.student_id,
                'answers':      {},
                'total': 0, 'max': 0,
                'all_confirmed': True,
            }
        d = students_by_lesson[lid][ans.student_id]
        d['answers'][ans.question.number] = ans
        if ans.score is not None:
            d['total'] += ans.score
        d['max'] += ans.question.score
        if not ans.is_confirmed:
            d['all_confirmed'] = False

    lessons_data = {
        lid: {
            'title': lesson_map.get(lid, str(lid)),
            'students': sorted(smap.values(), key=lambda x: x['student_num']),
        }
        for lid, smap in sorted(students_by_lesson.items())
    }

    return render(request, 'feedback/teacher_quiz_detail.html', {
        'quizset':      quizset,
        'questions':    questions,
        'lessons_data': lessons_data,
    })


# ── View: 교사 – 개별 학생 채점 ──────────────────────────────────

def teacher_grade_student(request, quizset_id, lesson_id, student_id):
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    quizset = get_object_or_404(QuizSet, id=quizset_id)
    answers = list(
        StudentAnswer.objects.filter(
            question__quizset=quizset,
            lesson_id=lesson_id,
            student_id=student_id,
        ).select_related('question').order_by('question__number')
    )
    if not answers:
        return redirect('teacher_quiz_detail', quizset_id=quizset_id)

    lesson = next((l for l in LESSONS if l['id'] == int(lesson_id)), None)

    if request.method == 'POST':
        for ans in answers:
            raw_score = request.POST.get(f'score_{ans.id}', '')
            raw_fb    = request.POST.get(f'feedback_{ans.id}', '').strip()
            if raw_score != '':
                try:
                    ans.score = max(0, min(ans.question.score, int(raw_score)))
                except ValueError:
                    pass
            ans.teacher_feedback = raw_fb
            ans.is_confirmed = True
            ans.save()
        return redirect('teacher_quiz_detail', quizset_id=quizset_id)

    return render(request, 'feedback/teacher_grade_student.html', {
        'quizset':      quizset,
        'answers':      answers,
        'lesson':       lesson,
        'student_id':   student_id,
        'student_name': answers[0].student_name,
    })


# ═══════════════════════════════════════════════════════════════
#  학생 피드백 데이터 리포트  (Report System)
# ═══════════════════════════════════════════════════════════════

# ── 구글 시트 실제 컬럼 레이아웃 ──────────────────────────────────
# [0] 날짜  [1] 수업명  [2] 학번(student_id)  [3] 번호(student_num)
# [4] 이름  [5] 핵심개념  [6] 문제해결  [7] 진로연결  [8] 심화학습  [9] 칭찬

# 수업명에서 반 이름 파싱: "8반 - 3차시" → "8반"
_CLASS_NAME_TO_CODE = {
    # 2학기 (1~5반)
    '1반': '101', '2반': '102', '3반': '103', '4반': '104', '5반': '105',
    # 1학기 (8~13반)
    '8반': '108', '9반': '109', '10반': '110',
    '11반': '111', '12반': '112', '13반': '113',
}
# 화면 표시 순서: 2학기(1~5반) → 1학기(8~13반)
CLASS_ORDER = ['1반', '2반', '3반', '4반', '5반',
               '8반', '9반', '10반', '11반', '12반', '13반']

def _class_from_title(title):
    """수업명 문자열에서 반 이름 반환. 예: '8반 - 3차시' → '8반'  ('1반' in '11반' 오판 방지용 정규식)"""
    m = re.match(r'\s*(\d+)반', str(title))
    if m:
        name = f"{int(m.group(1))}반"
        if name in _CLASS_NAME_TO_CODE:
            return name
    return '알 수 없음'

_CODE_TO_CLASS_NAME = {v: k for k, v in _CLASS_NAME_TO_CODE.items()}

def _class_from_student_id(student_id):
    """학번 앞 3자리로 반 이름 반환. 예: '11224' → '12반'"""
    code = str(student_id).strip()[:3]
    return _CODE_TO_CLASS_NAME.get(code, '알 수 없음')

def _class_code_from_title(title):
    """수업명에서 반 코드 반환. 예: '13반 - 11차시' → '113'"""
    return _CLASS_NAME_TO_CODE.get(_class_from_title(title))

def _expected_student_id_by_code(class_code, student_num):
    """반 코드 + 번호로 올바른 학번 계산. 예: '113', '29' → '11329'"""
    try:
        if not class_code:
            return None
        num_int = int(str(student_num).strip())
        expected = f'{class_code}{num_int:02d}'
        return expected if expected in _VALID_IDS else None
    except Exception:
        return None

# 수업명 → Lesson 객체 빠른 조회 딕셔너리
_TITLE_TO_LESSON = {l['title']: l for l in LESSONS}

# (하위 호환) lesson_id 기반 반 이름 반환
def _class_from_lesson_id(lesson_id):
    try:
        lid = int(lesson_id)
        prefix = lid // 100
        mapping = {10: '1반', 20: '2반', 30: '3반', 40: '4반', 50: '5반',
                   1: '8반', 2: '9반', 3: '10반', 4: '11반', 5: '12반', 6: '13반'}
        return mapping.get(prefix, f'기타({lid})')
    except Exception:
        return '알 수 없음'


def teacher_report(request):
    """교사용: 학생 피드백 데이터 전체 리포트 (웹)"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    error = None
    students_by_class = OrderedDict()

    try:
        sheet = get_sheet()
        rows = sheet.get_all_values()
        headers = rows[0] if rows else []
        data_rows = rows[1:] if len(rows) > 1 else []

        # 학생별로 집계
        # 실제 시트: [0]=날짜 [1]=수업명 [2]=학번 [3]=번호 [4]=이름 [5..9]=피드백
        student_map = {}  # student_id → dict
        for row in data_rows:
            if len(row) < 3:
                continue
            date      = row[0] if len(row) > 0 else ''
            title     = row[1] if len(row) > 1 else ''
            s_id      = row[2] if len(row) > 2 else ''
            s_num     = row[3] if len(row) > 3 else ''
            s_name    = row[4] if len(row) > 4 else ''
            summary   = row[5] if len(row) > 5 else ''
            problem   = row[6] if len(row) > 6 else ''
            career    = row[7] if len(row) > 7 else ''
            deeplearn = row[8] if len(row) > 8 else ''
            peer      = row[9] if len(row) > 9 else ''

            if not s_id:
                continue

            class_name = _class_from_student_id(s_id)

            if s_id not in student_map:
                student_map[s_id] = {
                    'student_id':   s_id,
                    'student_num':  s_num,
                    'student_name': s_name,
                    'class_name':   class_name,
                    'count':        0,
                    'submissions':  [],
                }
            student_map[s_id]['count'] += 1
            student_map[s_id]['submissions'].append({
                'date':      date,
                'title':     title,
                'summary':   summary,
                'problem':   problem,
                'career':    career,
                'deeplearn': deeplearn,
                'peer':      peer,
            })

        # 반별로 그룹화 → 번호순 정렬
        def _class_rank(cn):
            return CLASS_ORDER.index(cn) if cn in CLASS_ORDER else 99
        for s in sorted(student_map.values(),
                        key=lambda x: (_class_rank(x['class_name']), x['student_num'].zfill(3))):
            cn = s['class_name']
            if cn not in students_by_class:
                students_by_class[cn] = []
            students_by_class[cn].append(s)

    except Exception as e:
        error = f'데이터 불러오기 오류: {e}'

    filter_class = request.GET.get('class', '')
    if filter_class and filter_class in students_by_class:
        students_by_class = {filter_class: students_by_class[filter_class]}

    return render(request, 'feedback/teacher_report.html', {
        'students_by_class': students_by_class,
        'error':             error,
        'filter_class':      filter_class,
        'all_classes':       CLASS_ORDER,
    })


def ping(request):
    """콜드스타트 방지용 keep-alive 엔드포인트"""
    from django.http import JsonResponse
    return JsonResponse({'status': 'ok', 'time': datetime.now().isoformat()})


def teacher_report_excel(request):
    """교사용: 학생 피드백 데이터 엑셀 다운로드"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        sheet_data = get_sheet()
        rows = sheet_data.get_all_values()
        data_rows = rows[1:] if len(rows) > 1 else []

        # 학생별 집계
        # 실제 시트: [2]=학번 [3]=번호 [4]=이름 [5..9]=피드백
        student_map = {}
        for row in data_rows:
            if len(row) < 3:
                continue
            s_id   = row[2] if len(row) > 2 else ''
            s_num  = row[3] if len(row) > 3 else ''
            s_name = row[4] if len(row) > 4 else ''
            title  = row[1] if len(row) > 1 else ''
            if not s_id:
                continue
            class_name = _class_from_student_id(s_id)
            if s_id not in student_map:
                student_map[s_id] = {
                    'class': class_name, 'num': s_num, 'name': s_name,
                    'count': 0, 'submissions': []
                }
            student_map[s_id]['count'] += 1
            student_map[s_id]['submissions'].append({
                'date':  row[0], 'title': row[1],
                'summary':   row[5] if len(row) > 5 else '',
                'problem':   row[6] if len(row) > 6 else '',
                'career':    row[7] if len(row) > 7 else '',
                'deeplearn': row[8] if len(row) > 8 else '',
                'peer':      row[9] if len(row) > 9 else '',
            })

        wb = openpyxl.Workbook()
        wb.remove(wb.active)  # 기본 시트 삭제

        # ── 스타일 정의 ──
        hdr_fill   = PatternFill('solid', fgColor='2F5496')
        hdr_font   = Font(color='FFFFFF', bold=True, size=11)
        sub_fill   = PatternFill('solid', fgColor='D6E4F7')
        sub_font   = Font(bold=True, size=10)
        wrap_align = Alignment(wrap_text=True, vertical='top')
        center     = Alignment(horizontal='center', vertical='center')
        thin       = Side(style='thin', color='CCCCCC')
        border     = Border(left=thin, right=thin, top=thin, bottom=thin)

        def set_hdr(cell, value):
            cell.value = value
            cell.font = hdr_font
            cell.fill = hdr_fill
            cell.alignment = center
            cell.border = border

        def set_cell(cell, value, align=None):
            cell.value = value
            cell.alignment = align or wrap_align
            cell.border = border

        # ── 시트 1: 전체 요약 ──
        ws_sum = wb.create_sheet('전체요약')
        cols = ['반', '번호', '학번', '이름', '제출횟수', '제출차시목록']
        for ci, col in enumerate(cols, 1):
            set_hdr(ws_sum.cell(1, ci), col)
        ws_sum.row_dimensions[1].height = 22

        ri = 2
        for s in sorted(student_map.values(),
                        key=lambda x: (x['class'], x['num'].zfill(3))):
            titles = [sub['title'] for sub in s['submissions']]
            row_data = [
                s['class'], s['num'], list(student_map.keys())[list(student_map.values()).index(s)],
                s['name'], s['count'], ', '.join(titles)
            ]
            # student_id 찾기
            sid = next(k for k, v in student_map.items() if v is s)
            row_data[2] = sid
            for ci, val in enumerate(row_data, 1):
                set_cell(ws_sum.cell(ri, ci), val,
                         center if ci <= 5 else wrap_align)
            ri += 1

        ws_sum.column_dimensions['A'].width = 8
        ws_sum.column_dimensions['B'].width = 7
        ws_sum.column_dimensions['C'].width = 12
        ws_sum.column_dimensions['D'].width = 10
        ws_sum.column_dimensions['E'].width = 9
        ws_sum.column_dimensions['F'].width = 50

        # ── 반별 상세 시트 ──
        classes_order = CLASS_ORDER
        class_students = {cn: [] for cn in classes_order}
        for sid, s in student_map.items():
            cn = s['class']
            if cn in class_students:
                class_students[cn].append((sid, s))

        detail_cols = ['번호', '학번', '이름', '날짜', '차시', '핵심개념3가지', '오류/어려움과해결', '진로연결', '심화학습의지', '칭찬한마디']

        for cn in classes_order:
            students_in_class = sorted(class_students.get(cn, []),
                                       key=lambda x: x[1]['num'].zfill(3))
            if not students_in_class:
                continue

            ws = wb.create_sheet(cn)
            for ci, col in enumerate(detail_cols, 1):
                set_hdr(ws.cell(1, ci), col)
            ws.row_dimensions[1].height = 22

            ri = 2
            for sid, s in students_in_class:
                first = True
                for sub in s['submissions']:
                    num_cell  = ws.cell(ri, 1)
                    id_cell   = ws.cell(ri, 2)
                    name_cell = ws.cell(ri, 3)
                    if first:
                        set_cell(num_cell,  s['num'],  center)
                        set_cell(id_cell,   sid,       center)
                        set_cell(name_cell, s['name'], center)
                        first = False
                    else:
                        set_cell(num_cell,  '', center)
                        set_cell(id_cell,   '', center)
                        set_cell(name_cell, '', center)

                    set_cell(ws.cell(ri, 4),  sub['date'],      center)
                    set_cell(ws.cell(ri, 5),  sub['title'])
                    set_cell(ws.cell(ri, 6),  sub['summary'])
                    set_cell(ws.cell(ri, 7),  sub['problem'])
                    set_cell(ws.cell(ri, 8),  sub['career'])
                    set_cell(ws.cell(ri, 9),  sub['deeplearn'])
                    set_cell(ws.cell(ri, 10), sub['peer'])
                    ws.row_dimensions[ri].height = 60
                    ri += 1

            # 열 너비
            widths = [7, 12, 10, 18, 20, 35, 35, 35, 35, 25]
            for ci, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(ci)].width = w

        # ── HttpResponse 반환 ──
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)

        today = datetime.now().strftime('%Y%m%d')
        fname = f'feedback_report_{today}.xlsx'
        response = HttpResponse(
            buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{fname}"'
        return response

    except ImportError:
        return HttpResponse('openpyxl 패키지가 필요합니다. requirements.txt 확인 후 재배포하세요.', status=500)
    except Exception as e:
        return HttpResponse(f'오류: {e}', status=500)


# ═══════════════════════════════════════════════════════════════
#  학번 검증 및 정정 시스템  (Student ID Validation)
# ═══════════════════════════════════════════════════════════════

# CSV에서 추출한 실제 유효 학번 집합
_VALID_IDS = set(
    f'{cls}{num:02d}'
    for cls, count in [('101', 32), ('102', 32), ('103', 32), ('104', 32), ('105', 32),
                       ('108', 30), ('109', 30), ('110', 30),
                       ('111', 30), ('112', 29), ('113', 29)]
    for num in range(1, count + 1)
)

# lesson_id 앞자리 → 반 코드 매핑
_LESSON_CLASS_CODE = {10: '101', 20: '102', 30: '103', 40: '104', 50: '105',
                      1: '108', 2: '109', 3: '110', 4: '111', 5: '112', 6: '113'}
_CLASS_CODE_NAME   = {'101': '1반', '102': '2반', '103': '3반', '104': '4반', '105': '5반',
                      '108': '8반', '109': '9반', '110': '10반',
                      '111': '11반', '112': '12반', '113': '13반'}


def _expected_student_id(lesson_id, student_num):
    """lesson_id + 번호로 올바른 학번 계산.  예) lesson_id=103, num='15' → '10815'"""
    try:
        prefix = int(lesson_id) // 100
        code   = _LESSON_CLASS_CODE.get(prefix)
        if not code:
            return None
        num_int = int(str(student_num).strip())
        expected = f'{code}{num_int:02d}'
        return expected if expected in _VALID_IDS else None
    except Exception:
        return None


def teacher_validate_ids(request):
    """교사용: 구글 시트 학번 검증 및 정정 페이지"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    error = success = None
    rows_info = []   # 분석 결과
    total = ok = wrong = unknown = 0

    try:
        sheet   = get_sheet()
        all_rows = sheet.get_all_values()
        data_rows = all_rows[1:] if len(all_rows) > 1 else []

        for i, row in enumerate(data_rows, start=2):   # 시트 행 번호 (1=헤더)
            if len(row) < 3:
                continue
            date         = row[0]
            title        = row[1]
            entered_id   = row[2].strip()   # C열: 학번
            student_num  = row[3] if len(row) > 3 else ''  # D열: 번호
            student_name = row[4] if len(row) > 4 else ''  # E열: 이름

            if not entered_id:
                continue
            total += 1
            # 제목에서 반 코드를 먼저 추출, 없으면 입력 학번 앞 3자리로 판단
            class_code = _class_code_from_title(title)
            if not class_code and len(entered_id) >= 3 and entered_id[:3] in _CLASS_NAME_TO_CODE.values():
                class_code = entered_id[:3]
            expected   = _expected_student_id_by_code(class_code, student_num)

            if expected is None:
                status = 'unknown'
                unknown += 1
            elif entered_id == expected:
                status = 'ok'
                ok += 1
            else:
                status = 'wrong'
                wrong += 1

            rows_info.append({
                'row':          i,
                'date':         date,
                'title':        title,
                'student_num':  student_num,
                'student_name': student_name,
                'entered_id':   entered_id,
                'expected_id':  expected or '알 수 없음',
                'status':       status,
            })

    except Exception as e:
        error = f'구글 시트 읽기 오류: {e}'

    # "정정 적용" POST 처리
    if request.method == 'POST' and not error:
        action = request.POST.get('action')
        if action == 'fix_all':
            try:
                sheet    = get_sheet()
                all_rows = sheet.get_all_values()
                data_rows = all_rows[1:]
                fixed = 0
                for i, row in enumerate(data_rows, start=2):
                    if len(row) < 3:
                        continue
                    title       = row[1]
                    entered_id  = row[2].strip()  # C열: 학번
                    student_num = row[3] if len(row) > 3 else ''
                    class_code  = _class_code_from_title(title)
                    if not class_code and len(entered_id) >= 3 and entered_id[:3] in _CLASS_NAME_TO_CODE.values():
                        class_code = entered_id[:3]
                    expected    = _expected_student_id_by_code(class_code, student_num)
                    if expected and entered_id != expected:
                        sheet.update_cell(i, 3, expected)   # C열(gspread 1-based) = 학번
                        fixed += 1
                success = f'✓ {fixed}건의 학번이 자동 정정되었습니다.'
                # 목록 갱신
                return redirect('/teacher/validate/?fixed=' + str(fixed))
            except Exception as e:
                error = f'정정 중 오류: {e}'

    fixed_count = request.GET.get('fixed')
    if fixed_count:
        success = f'✓ {fixed_count}건의 학번이 자동 정정되었습니다.'

    wrong_rows   = [r for r in rows_info if r['status'] == 'wrong']
    unknown_rows = [r for r in rows_info if r['status'] == 'unknown']

    return render(request, 'feedback/teacher_validate.html', {
        'rows_info':    rows_info,
        'wrong_rows':   wrong_rows,
        'unknown_rows': unknown_rows,
        'total':   total,
        'ok':      ok,
        'wrong':   wrong,
        'unknown': unknown,
        'error':   error,
        'success': success,
    })


# ═══════════════════════════════════════════════════════════════
#  중복 피드백 제거  (Deduplication)
# ═══════════════════════════════════════════════════════════════

def teacher_dedup(request):
    """교사용: 구글 시트 main 시트에서 중복 피드백 제거 (같은 lesson_id + student_id 중 마지막만 유지)"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    error = success = None
    preview_groups = []   # 중복 그룹 미리보기용
    total_dups = 0
    analyzed = False

    try:
        sheet    = get_sheet()
        all_rows = sheet.get_all_values()
        header   = all_rows[0] if all_rows else []
        data_rows = all_rows[1:] if len(all_rows) > 1 else []

        # (수업명, 학번) → [(sheet_row_index, row_data), ...]
        from collections import defaultdict
        key_map = defaultdict(list)
        for i, row in enumerate(data_rows, start=2):  # 시트 행 번호 (헤더=1)
            if len(row) < 3:
                continue
            title      = row[1].strip()   # B열: 수업명
            student_id = row[2].strip()   # C열: 학번
            if not title or not student_id:
                continue
            key_map[(title, student_id)].append((i, row))

        # 중복 그룹만 추출
        dup_groups = {k: v for k, v in key_map.items() if len(v) > 1}
        total_dups = sum(len(v) - 1 for v in dup_groups.values())  # 삭제될 행 수
        analyzed = True

        # 미리보기용 데이터 (최대 20개 그룹)
        for (title, sid), rows_list in list(dup_groups.items())[:20]:
            keep = rows_list[-1]
            delete_rows = rows_list[:-1]
            preview_groups.append({
                'lesson_id':     title,           # 수업명으로 표시
                'student_id':    sid,
                'student_name':  keep[1][4] if len(keep[1]) > 4 else '',  # E열: 이름
                'lesson_title':  title,
                'count':         len(rows_list),
                'keep_row':      keep[0],
                'delete_count':  len(delete_rows),
            })

    except Exception as e:
        error = f'구글 시트 읽기 오류: {e}'

    # POST: 실제 삭제 실행
    if request.method == 'POST' and not error:
        action = request.POST.get('action')
        if action == 'dedup_all':
            try:
                sheet    = get_sheet()
                all_rows = sheet.get_all_values()
                data_rows = all_rows[1:] if len(all_rows) > 1 else []

                from collections import defaultdict
                key_map = defaultdict(list)
                for i, row in enumerate(data_rows, start=2):
                    if len(row) < 3:
                        continue
                    title      = row[1].strip()  # B열: 수업명
                    student_id = row[2].strip()  # C열: 학번
                    if not title or not student_id:
                        continue
                    key_map[(title, student_id)].append(i)  # 시트 행 번호만 저장

                # 삭제할 행 번호 수집 (각 그룹에서 마지막 제외하고 모두)
                rows_to_delete = []
                for v in key_map.values():
                    if len(v) > 1:
                        rows_to_delete.extend(v[:-1])  # 마지막 행만 보존

                # 행 번호 내림차순으로 정렬하여 삭제 (위에서 삭제하면 인덱스 밀림 방지)
                rows_to_delete.sort(reverse=True)
                deleted = len(rows_to_delete)

                for row_num in rows_to_delete:
                    sheet.delete_rows(row_num)

                success = f'✓ {deleted}개의 중복 행이 삭제되었습니다. (각 학생별 마지막 제출 기록 보존)'
                # 분석 데이터 초기화
                preview_groups = []
                total_dups = 0

            except Exception as e:
                error = f'삭제 중 오류: {e}'

    return render(request, 'feedback/teacher_dedup.html', {
        'error':          error,
        'success':        success,
        'preview_groups': preview_groups,
        'total_dups':     total_dups,
        'analyzed':       analyzed,
        'group_count':    len(preview_groups),
    })


def teacher_validate_excel(request):
    """교사용: 학번 검증 결과 엑셀 다운로드"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        sheet    = get_sheet()
        all_rows = sheet.get_all_values()
        data_rows = all_rows[1:] if len(all_rows) > 1 else []

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = '학번정정목록'

        thin = Side(style='thin', color='CCCCCC')
        brd  = Border(left=thin, right=thin, top=thin, bottom=thin)
        ctr  = Alignment(horizontal='center', vertical='center')
        wrap = Alignment(wrap_text=True, vertical='center')

        headers = ['시트행', '날짜', '차시', '번호', '이름', '입력학번', '정확한학번', '상태']
        fill_hdr = PatternFill('solid', fgColor='2F5496')
        for ci, h in enumerate(headers, 1):
            c = ws.cell(1, ci, h)
            c.font = Font(color='FFFFFF', bold=True)
            c.fill = fill_hdr
            c.alignment = ctr
            c.border = brd

        fill_ok  = PatternFill('solid', fgColor='D6F5D6')
        fill_bad = PatternFill('solid', fgColor='FFD6D6')
        fill_unk = PatternFill('solid', fgColor='FFF5D6')

        ri = 2
        for row in data_rows:
            if len(row) < 3:
                continue
            title        = row[1]
            entered_id   = row[2].strip()  # C열: 학번
            student_num  = row[3] if len(row) > 3 else ''
            student_name = row[4] if len(row) > 4 else ''
            class_code   = _class_code_from_title(title)
            if not class_code and len(entered_id) >= 3 and entered_id[:3] in _CLASS_NAME_TO_CODE.values():
                class_code = entered_id[:3]
            expected     = _expected_student_id_by_code(class_code, student_num)

            if not entered_id:
                continue
            if expected is None:
                status, fill = '번호오류', fill_unk
            elif entered_id == expected:
                status, fill = '정상', fill_ok
            else:
                status, fill = '오류→정정필요', fill_bad

            vals = [ri - 1, row[0], row[1], student_num,
                    student_name,
                    entered_id, expected or '확인불가', status]
            for ci, v in enumerate(vals, 1):
                c = ws.cell(ri, ci, v)
                c.alignment = ctr if ci != 3 else wrap
                c.border = brd
                c.fill = fill
            ri += 1

        for ci, w in enumerate([7, 18, 22, 7, 10, 12, 12, 14], 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(ci)].width = w
        ws.row_dimensions[1].height = 22

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        today = datetime.now().strftime('%Y%m%d')
        response = HttpResponse(
            buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="id_validation_{today}.xlsx"'
        return response
    except Exception as e:
        return HttpResponse(f'오류: {e}', status=500)


# ═══════════════════════════════════════════════════════════════
#  워드클라우드 브레인스토밍  (Word Cloud)
#  - 교사가 질문 등록 → 학생 익명 참여 → 교사 화면에 실시간 표시
#  - 메모리 + 구글 시트 이중 저장 (재시작·슬립 후에도 복구)
#
#  ▸ 사용법: views.py 의 기존 워드클라우드 블록 전체를 이 파일로 통째로 교체
#            (cloud_join 은 이 파일 안에 포함되어 있습니다)
# ═══════════════════════════════════════════════════════════════

import random as _random
import re as _wc_re
import threading as _wc_threading
import time as _wc_time
from django.http import JsonResponse

# 진행 중인 세션들: {코드: {'q': 질문, 'words': [단어...], 'created': datetime}}
_WC_SESSIONS = {}

_WC_SHEET_NAME = '워드클라우드'

# 시트에 남기는 상태 표시
_WC_START = '__START__'      # 세션 시작
_WC_CLEAR = '__CLEAR__'      # 단어 전체 지움
_WC_CLOSE = '__CLOSED__'     # 세션 종료


def _wc_new_code():
    """중복되지 않는 4자리 참여 코드 생성"""
    for _ in range(50):
        c = str(_random.randint(1000, 9999))
        if c not in _WC_SESSIONS:
            return c
    return str(_random.randint(1000, 9999))


def _wc_cleanup():
    """3시간 지난 세션은 메모리에서 내림 (시트 기록은 남으므로 복구 가능)"""
    now = datetime.now()
    for c in list(_WC_SESSIONS.keys()):
        if (now - _WC_SESSIONS[c]['created']).total_seconds() > 10800:
            del _WC_SESSIONS[c]


def _wc_normalize(word):
    """
    단어 정리: 특수문자(!?#+&@%~^♥ 등)·이모지는 그대로 살리고,
    눈에 안 보이는 제어문자/폭 0 문자만 제거한 뒤 공백 정리, 길이 제한.
    (화면 표시는 textContent, 시트 저장은 RAW라 특수문자가 들어와도 안전)
    """
    import unicodedata as _ud
    w = _ud.normalize('NFC', str(word))
    # 제어문자(Cc), 서식문자(Cf: 폭 0 공백 등), 미할당/사설영역 제거 — 단 이모지 결합용 ZWJ(U+200D)는 유지
    w = ''.join(ch for ch in w
                if ch == '‍' or not _ud.category(ch).startswith('C')
                or ch in '\t\n\r')
    w = _wc_re.sub(r'\s+', ' ', w).strip()
    return w[:20]


# ── 구글 시트 연동 ──────────────────────────────────────────────

def _wc_sheet():
    """워드클라우드 전용 탭 반환. 없으면 헤더까지 만들어서 생성."""
    ss = get_sheet().spreadsheet          # 기존 인증 로직 그대로 재사용
    try:
        return ss.worksheet(_WC_SHEET_NAME)
    except Exception:
        ws = ss.add_worksheet(title=_WC_SHEET_NAME, rows=3000, cols=5)
        ws.append_row(['시각', '코드', '질문', '단어'])
        return ws


def _wc_log(code, question, word):
    """한 줄 기록. 백그라운드라 학생 응답이 느려지지 않습니다."""
    def job():
        try:
            _wc_sheet().append_row([
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                str(code), str(question), str(word)
            ])
        except Exception as e:
            print(f"워드클라우드 시트 저장 오류: {e}")

    _wc_threading.Thread(target=job, daemon=True).start()


def _wc_sheet_rows():
    """
    시트 전체 값을 읽어온다. 일시적 오류(네트워크 지연, API 순간 오류 등)에 대비해
    실패하면 0.5초 쉬었다가 한 번 더 시도한다. 그래도 실패하면 None.
    """
    for attempt in range(2):
        try:
            return _wc_sheet().get_all_values()
        except Exception as e:
            if attempt == 0:
                _wc_time.sleep(0.5)
                continue
            print(f"워드클라우드 시트 읽기 오류(재시도 후에도 실패): {e}")
            return None


def _wc_replay(rows, only_code=None):
    """
    시트 기록을 위에서 아래로 재생해 각 코드의 최종 상태를 만든다.
    {코드: {'q': 질문, 'words': [...], 'closed': bool}}
    """
    state = {}
    for r in rows[1:]:                     # 헤더 건너뛰기
        if len(r) < 4:
            continue
        c, q, w = r[1], r[2], r[3]
        if only_code and c != only_code:
            continue

        if w == _WC_START:
            state[c] = {'q': q, 'words': [], 'closed': False}
            continue

        s = state.setdefault(c, {'q': q, 'words': [], 'closed': False})
        if q:
            s['q'] = q

        if w == _WC_CLEAR:
            s['words'] = []
        elif w == _WC_CLOSE:
            s['closed'] = True
        elif w:
            s['words'].append(w)
    return state


def _wc_get(code):
    """
    메모리에서 세션을 찾고, 없으면 시트에서 복구한다.
    시트 읽기는 메모리에 없을 때만 일어나므로 API 호출량은 미미합니다.
    """
    code = str(code).strip()
    if not code:
        return None

    s = _WC_SESSIONS.get(code)
    if s:
        return s

    rows = _wc_sheet_rows()
    if rows is None:
        return None

    st = _wc_replay(rows, only_code=code).get(code)
    if not st or st['closed']:
        return None

    _WC_SESSIONS[code] = {
        'q': st['q'],
        'words': st['words'],
        'created': datetime.now(),         # 복구 시점 기준으로 타이머 재시작
    }
    return _WC_SESSIONS[code]


_WC_CLOSED_CACHE = {}   # 종료된 세션은 더 이상 안 바뀌므로 한 번 읽으면 계속 재사용


def _wc_get_any(code):
    """
    진행중/종료 상관없이 코드의 최종 상태를 가져온다 (이력 보기 전용).
    _wc_get()과 달리 종료된 세션도 그대로 반환한다. 메모리(_WC_SESSIONS)는
    건드리지 않으므로 진행중인 세션의 동작에는 영향을 주지 않는다.
    종료된 세션은 더 이상 바뀌지 않으므로 한 번 읽으면 캐시해서 재사용한다
    (안 그러면 화면이 2초마다 폴링할 때마다 시트를 통째로 다시 읽어서 느려짐).
    """
    code = str(code).strip()
    if not code:
        return None

    cached = _WC_CLOSED_CACHE.get(code)
    if cached:
        return cached

    rows = _wc_sheet_rows()
    if rows is None:
        return None

    st = _wc_replay(rows, only_code=code).get(code)
    if st and st['closed']:
        _WC_CLOSED_CACHE[code] = st   # 종료 확정된 것만 캐시
    return st


def _wc_list():
    """교사 화면에 띄울 세션 목록(진행중+종료 전체 이력). 메모리 + 시트를 합쳐서 반환."""
    out = {c: {'code': c, 'q': v['q'], 'n': len(v['words']), 'closed': False}
           for c, v in _WC_SESSIONS.items()}
    rows = _wc_sheet_rows()
    if rows is not None:
        for c, st in _wc_replay(rows).items():
            if c in out:
                continue
            out[c] = {'code': c, 'q': st['q'], 'n': len(st['words']), 'closed': st['closed']}
    return [out[c] for c in sorted(out)]


# ── View: 교사 화면 (질문 등록 + 결과 표시) ─────────────────────

def cloud_teacher(request):
    """교사용 워드클라우드 화면"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    _wc_cleanup()

    if request.method == 'POST':
        action = request.POST.get('action', '')
        code = request.POST.get('code', '')

        if action == 'new':
            q = request.POST.get('question', '').strip()
            if q:
                code = _wc_new_code()
                _WC_SESSIONS[code] = {'q': q, 'words': [], 'created': datetime.now()}
                _wc_log(code, q, _WC_START)
                return redirect(f'/cloud/?code={code}')

        elif action == 'clear':
            session = _wc_get(code)
            if session:
                session['words'] = []
                _wc_log(code, session['q'], _WC_CLEAR)
                return redirect(f'/cloud/?code={code}')

        elif action == 'close':
            session = _wc_get(code)
            if session:
                _wc_log(code, session['q'], _WC_CLOSE)
                _WC_SESSIONS.pop(code, None)
                return redirect('/cloud/')

    code = request.GET.get('code', '').strip()
    session = _wc_get(code) if code else None

    # 진행중인 세션이 아니면(종료됨/서버 재시작 등) 이력에서 읽기 전용으로 복구
    archived = None
    if code and not session:
        archived = _wc_get_any(code)

    found = bool(session or archived)
    return render(request, 'feedback/cloud_teacher.html', {
        'code': code if found else '',
        'question': (session['q'] if session else archived['q']) if found else '',
        'active': bool(session),
        'closed': bool(archived),
        'sessions': _wc_list(),
    })


# ── View: 학생 참여 화면 ────────────────────────────────────────

def cloud_join(request):
    """학생용 입력 화면 (익명, 무제한 입력)"""
    _wc_cleanup()
    code = (request.GET.get('code') or request.POST.get('code') or '').strip()

    if request.method == 'POST':
        word = _wc_normalize(request.POST.get('word', ''))
        session = _wc_get(code) if code else None
        if not session:
            return render(request, 'feedback/cloud_join.html', {
                'code': code, 'error': '참여 코드를 다시 확인해주세요.'})
        if not word:
            return render(request, 'feedback/cloud_join.html', {
                'code': code, 'question': session['q'],
                'error': '단어를 입력해주세요.',
                'sent': request.session.get('wc_sent_' + code, 0)})
        if len(session['words']) >= 3000:
            return render(request, 'feedback/cloud_join.html', {
                'code': code, 'question': session['q'],
                'error': '응답이 가득 찼습니다.'})

        session['words'].append(word)
        _wc_log(code, session['q'], word)
        n = request.session.get('wc_sent_' + code, 0) + 1
        request.session['wc_sent_' + code] = n
        return render(request, 'feedback/cloud_join.html', {
            'code': code, 'question': session['q'],
            'success': word, 'sent': n})

    session = _wc_get(code) if code else None
    return render(request, 'feedback/cloud_join.html', {
        'code': code,
        'question': session['q'] if session else '',
        'error': '참여 코드를 확인해주세요.' if (code and not session) else '',
        'sent': request.session.get('wc_sent_' + code, 0) if code else 0,
    })


# ── View: 워드클라우드 데이터 (교사 화면이 주기적으로 호출) ──────

def cloud_data(request, code):
    """단어별 빈도 JSON 반환 (진행중 세션 우선, 없으면 이력에서 읽기 전용으로 조회)"""
    session = _wc_get(code) or _wc_get_any(code)
    if not session:
        return JsonResponse({'ok': False, 'error': 'no_session'})

    counter = {}
    for w in session['words']:
        counter[w] = counter.get(w, 0) + 1
    items = sorted(counter.items(), key=lambda x: (-x[1], x[0]))

    return JsonResponse({
        'ok': True,
        'question': session['q'],
        'closed': session.get('closed', False),
        'total': len(session['words']),
        'unique': len(counter),
        'words': [{'text': t, 'count': n} for t, n in items[:80]],
    })



# ═══════════════════════════════════════════════════════════════
#  AI 수업 리포트  (Lesson Journal)
#  노션 자동 요약(매 차시·반별)과 겹치지 않도록 두 가지를 제공합니다.
#   1) 기간 분석: 반 + 기간(여러 차시)을 묶어 흐름·반복 어려움·참여 추이 분석
#   2) 학생 누적 기록: 한 학생의 전체 응답을 모아 탐구·진로·성장 흐름과 과세특 근거 정리
#  - 결과는 구글 시트 'AI리포트' 탭에 영구 저장, 교사가 수정·저장·엑셀 다운로드
# ═══════════════════════════════════════════════════════════════

_REPORT_SHEET_NAME = 'AI리포트'
_REPORT_HEADERS = ['생성시각', '종류', '반', '대상', '키', '교사메모', '본문', '수정시각']
# Render 무료 플랜(gunicorn 기본 30초 제한) 안에서 끝나도록 빠른 모델을 기본값으로 사용
_JOURNAL_MODEL = os.environ.get('JOURNAL_MODEL', 'claude-haiku-4-5-20251001')
_JOURNAL_CACHE = {'ws': None, 'rows': None, 'feedback': None, 'feedback_at': 0}
_FEEDBACK_TTL = 60   # 피드백 원본은 60초 동안 재사용 (반·학생 전환이 빨라짐)


# ── 시트 입출력 ─────────────────────────────────────────────────

def _journal_sheet():
    """AI리포트 전용 탭 반환. 없으면 헤더까지 만들어서 생성. 한 번 찾으면 재사용."""
    if _JOURNAL_CACHE['ws'] is not None:
        return _JOURNAL_CACHE['ws']
    ss = get_sheet().spreadsheet
    try:
        ws = ss.worksheet(_REPORT_SHEET_NAME)
    except Exception:
        ws = ss.add_worksheet(title=_REPORT_SHEET_NAME, rows=1000, cols=len(_REPORT_HEADERS))
        ws.append_row(_REPORT_HEADERS)
    _JOURNAL_CACHE['ws'] = ws
    return ws


def _cached_feedback_rows(force=False):
    """피드백 시트 전체 값 (60초 캐시)"""
    import time
    if (force or _JOURNAL_CACHE['feedback'] is None
            or time.time() - _JOURNAL_CACHE['feedback_at'] > _FEEDBACK_TTL):
        _JOURNAL_CACHE['feedback'] = get_sheet().get_all_values()
        _JOURNAL_CACHE['feedback_at'] = time.time()
    return _JOURNAL_CACHE['feedback']


def _cached_reports(force=False):
    """AI리포트 시트 → {키: {...}} (저장할 때만 다시 읽음)"""
    if force or _JOURNAL_CACHE['rows'] is None:
        result = {}
        values = _journal_sheet().get_all_values()
        for i, row in enumerate(values[1:], start=2):
            row = row + [''] * (len(_REPORT_HEADERS) - len(row))
            if not row[4]:
                continue
            result[row[4]] = {
                'row': i, 'created': row[0], 'kind': row[1], 'class_name': row[2],
                'target': row[3], 'key': row[4], 'note': row[5], 'body': row[6],
                'updated': row[7],
            }
        _JOURNAL_CACHE['rows'] = result
    return _JOURNAL_CACHE['rows']


def _report_upsert(kind, class_name, target, key, note, body, regenerated):
    """키 기준으로 있으면 덮어쓰고, 없으면 새 줄 추가"""
    ws = _journal_sheet()
    existing = _cached_reports(force=True)
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    old = existing.get(key)
    created = now if (regenerated or not old) else old['created']
    values = [created, kind, class_name, target, key, note, body, now]
    if old:
        ws.update(range_name=f"A{old['row']}:H{old['row']}", values=[values])
    else:
        ws.append_row(values)
    _cached_reports(force=True)


# ── 데이터 정리 ─────────────────────────────────────────────────

def _chapter_of(lesson):
    m = re.search(r'(\d+)차시', lesson['title'])
    return int(m.group(1)) if m else 0


def _class_size(class_name):
    code = _CLASS_NAME_TO_CODE.get(class_name)
    return sum(1 for sid in _VALID_IDS if sid.startswith(code)) if code else 0


def _clip(s, n):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    return s if len(s) <= n else s[:n] + '…'


def _feedback_by_lesson(rows):
    """{수업명: {학번: {이름, 응답...}}} — 같은 학번은 마지막 제출만 사용"""
    out = defaultdict(dict)
    for row in rows[1:]:
        if len(row) < 3 or not row[1] or not row[2]:
            continue
        row = row + [''] * (10 - len(row))
        out[row[1]][row[2]] = {
            'name': row[4].strip(), 'summary': row[5], 'problem': row[6],
            'career': row[7], 'deeplearn': row[8], 'peer': row[9],
        }
    return out


def _period_stats(by_lesson, class_name, start, end):
    """기간 안의 차시별 제출 현황 + 학생별 제출 횟수 (AI 없이 계산)"""
    size = _class_size(class_name)
    lessons = [l for l in LESSONS if l['class'] == class_name and start <= l['date'] <= end]
    lessons.sort(key=lambda l: (l['date'], _chapter_of(l)))
    per_lesson, per_student, names = [], defaultdict(int), {}
    for l in lessons:
        subs = by_lesson.get(l['title'], {})
        for sid, r in subs.items():
            per_student[sid] += 1
            if r['name']:
                names[sid] = r['name']
        per_lesson.append({
            'title': l['title'], 'date': l['date'], 'chapter': _chapter_of(l),
            'submitted': len(subs),
            'rate': round(len(subs) * 100 / size) if size else 0,
        })
    code = _CLASS_NAME_TO_CODE.get(class_name, '')
    held = [p for p in per_lesson if p['submitted'] > 0]
    low = []
    if len(held) >= 2:
        for sid in sorted(x for x in _VALID_IDS if x.startswith(code)):
            cnt = per_student.get(sid, 0)
            if cnt <= len(held) // 2:
                low.append({'student_id': sid, 'name': names.get(sid, ''), 'count': cnt})
    total = sum(p['submitted'] for p in per_lesson)
    return {
        'lessons': per_lesson,
        'held': len(held),
        'size': size,
        'avg_rate': round(sum(p['rate'] for p in held) / len(held)) if held else 0,
        'total': total,
        'low': low,
    }


def _student_records(rows, student_id):
    """한 학생의 전체 제출 (차시 순) + 다른 학생이 이 학생을 칭찬한 문장"""
    mine, name = {}, ''
    for row in rows[1:]:
        if len(row) >= 3 and row[2] == student_id and row[1]:
            row = row + [''] * (10 - len(row))
            name = row[4].strip() or name
            mine[row[1]] = {
                'title': row[1], 'summary': row[5], 'problem': row[6],
                'career': row[7], 'deeplearn': row[8], 'peer': row[9],
            }

    def order(rec):
        l = _TITLE_TO_LESSON.get(rec['title'])
        return (l['date'], _chapter_of(l)) if l else ('9999', 0)
    records = sorted(mine.values(), key=order)
    for r in records:
        l = _TITLE_TO_LESSON.get(r['title'])
        r['date'] = l['date'] if l else ''

    praised = []
    if len(name) >= 2:
        code = student_id[:3]
        for row in rows[1:]:
            if len(row) >= 10 and row[2] != student_id and row[2][:3] == code and name in row[9]:
                praised.append(row[9].replace(name, '이 학생'))
    return name, records, praised


# ── Claude 호출 ─────────────────────────────────────────────────

def _ask_claude(prompt, max_tokens=4000):
    api_key = os.environ.get('ANTHROPIC_API_KEY', '')
    if not api_key:
        return None, 'ANTHROPIC_API_KEY가 설정되어 있지 않습니다.'
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key, timeout=120.0, max_retries=1)
        msg = client.messages.create(
            model=_JOURNAL_MODEL, max_tokens=max_tokens,
            messages=[{'role': 'user', 'content': prompt}],
        )
        # 최신 모델은 답변 앞에 '생각(thinking)' 블록을 붙일 수 있으므로 text 블록만 모음
        text = ''.join(getattr(b, 'text', '') for b in msg.content
                       if getattr(b, 'type', '') == 'text').strip()
        if not text:
            if getattr(msg, 'stop_reason', '') == 'max_tokens':
                return None, 'AI 응답이 길이 제한에 걸렸습니다. 기간을 줄여 다시 시도해 주세요.'
            return None, 'AI가 빈 응답을 보냈습니다. 잠시 후 다시 시도해 주세요.'
        return text, None
    except Exception as e:
        print(f"AI 리포트 생성 오류: {e}")
        return None, f'AI 생성 중 오류가 발생했습니다: {e}'


_FORMAT_RULES = """작성 규칙:
- 아래 ■ 머리말 형식을 그대로 지키고, 각 항목은 2~4문장 또는 '- '로 시작하는 짧은 목록으로 씁니다.
- 자료에 없는 내용을 지어내지 마세요. 근거가 부족한 항목은 "자료에서 확인되지 않음"이라고 씁니다.
- 근거가 된 차시를 (3차시), (5·7차시)처럼 괄호로 표시합니다.
- 마크다운 기호(#, **)는 쓰지 말고 ■ 머리말만 사용합니다."""


def _period_prompt(class_name, start, end, stats, by_lesson, note):
    blocks, budget = [], 24000
    held = max(stats['held'], 1)
    per_resp = 110 if held <= 8 else 60
    # 기간이 길어도 최근 차시가 잘리지 않도록, 차시마다 같은 수의 응답만 고르게 사용
    per_lesson = max(3, budget // (held * (2 * per_resp + 90)))
    for p in stats['lessons']:
        subs = by_lesson.get(p['title'], {})
        if not subs:
            continue
        lines = [f"[{p['chapter']}차시 · {p['date']} · {p['submitted']}명 제출]"]
        picked = sorted(subs.values(), key=lambda r: -len(r['summary'] + r['problem']))[:per_lesson]
        for r in picked:
            lines.append(f"- 배움: {_clip(r['summary'], per_resp)} / 어려움: {_clip(r['problem'], per_resp)}"
                         f" / 심화: {_clip(r['deeplearn'], 60)}")
        blocks.append('\n'.join(lines))
    data = '\n\n'.join(blocks)[:budget]
    rate_line = ', '.join(f"{p['chapter']}차시 {p['rate']}%" for p in stats['lessons'] if p['submitted'])
    return f"""당신은 고등학교 정보 교사의 수업 분석을 돕는 조수입니다.
{class_name}의 {start}~{end} 기간({stats['held']}개 차시) 학생 수업 피드백입니다.
매 차시 요약은 이미 따로 하고 있으므로, 여기서는 '여러 차시를 묶어서 볼 때만 보이는 흐름'에 집중하세요.

[차시별 제출률] {rate_line or '(없음)'}
[교사 메모] {note or '(없음)'}

[학생 응답 — 이름·학번 제외]
{data}

{_FORMAT_RULES}

■ 기간 요약 (이 기간에 다룬 내용과 전체 분위기)
■ 이해의 흐름 (차시가 지나며 학생들의 이해가 어떻게 변했는지)
■ 반복되는 어려움 (2개 차시 이상 계속 나온 어려움과 추정 원인)
■ 해결된 어려움 (초반엔 어려워했지만 나중에 줄어든 것)
■ 관심과 심화 경향 (학생들이 계속 궁금해하는 주제)
■ 참여 추이 해석 (제출률 변화가 의미하는 점)
■ 다음 단원 전략 (위 분석에 근거한 구체적 제안 3가지)"""


def _student_prompt(class_name, records, praised, note):
    lines = []
    per = 160 if len(records) <= 25 else 100
    for r in records:
        l = _TITLE_TO_LESSON.get(r['title'])
        ch = f"{_chapter_of(l)}차시" if l else r['title']
        lines.append(f"[{ch} {r['date']}] 배움: {_clip(r['summary'], per)} / 문제해결: {_clip(r['problem'], per)}"
                     f" / 진로: {_clip(r['career'], per)} / 심화: {_clip(r['deeplearn'], per)}")
    data = '\n'.join(lines)[:20000]
    peers = '\n'.join(f"- {_clip(p, 120)}" for p in praised[:15]) or '(없음)'
    return f"""당신은 고등학교 정보 교사의 학생 관찰 기록을 돕는 조수입니다.
{class_name} 한 학생이 {len(records)}개 차시에 걸쳐 제출한 수업 피드백입니다. (이름·학번 제외)

[교사 관찰 메모] {note or '(없음)'}

[학생 응답 — 차시 순]
{data}

[다른 학생들이 이 학생을 칭찬한 내용]
{peers}

{_FORMAT_RULES}
- '이 학생'이라고 지칭하고, 평가는 응답에서 드러난 행동과 표현으로만 판단합니다.

■ 참여 특징 (응답의 성실도·구체성 변화)
■ 탐구 주제의 흐름 (관심을 보인 주제가 어떻게 이어지고 깊어졌는지)
■ 문제 해결 사례 (스스로 어려움을 해결한 구체적 장면 2~3개)
■ 진로 연결 (반복해서 언급한 진로·관심 분야와 수업 내용의 연결)
■ 동료 관계 (다른 학생의 칭찬에서 드러난 모습)
■ 과세특 근거 문장 후보 (생활기록부에 옮길 수 있는 관찰 문장 3~4개, '~함', '~임'체, 근거 차시 표시)"""


# ── 백그라운드 생성 ──────────────────────────────────────────────
#  Render(gunicorn)는 요청이 30초를 넘으면 끊기므로, AI 생성은 별도 스레드에서 하고
#  화면은 몇 초마다 상태를 확인합니다.

_JOBS = {}   # {키: {'status': 'running'|'done'|'error', 'error': str, 'started': 'YYYY-MM-DD HH:MM'}}


def _start_job(key, prompt, kind, class_name, target, note):
    import time
    started = datetime.now().strftime('%Y-%m-%d %H:%M')
    _JOBS[key] = {'status': 'running', 'error': '', 'started': started, 't': time.time()}

    def work():
        body, err = _ask_claude(prompt)
        if err:
            _JOBS[key].update(status='error', error=err)
            return
        try:
            _report_upsert(kind, class_name, target, key, note, body, True)
            _JOBS[key]['status'] = 'done'
        except Exception as e:
            _JOBS[key].update(status='error', error=f'생성은 됐지만 시트 저장에 실패했습니다: {e}')
    threading.Thread(target=work, daemon=True).start()
    return started


def teacher_journal_status(request):
    """생성 진행 상태 확인 (화면이 3초마다 호출)"""
    from django.http import JsonResponse
    import time
    if not request.session.get('teacher_auth'):
        return JsonResponse({'status': 'error', 'error': '로그인이 필요합니다.'})
    key = request.GET.get('key', '')
    since = request.GET.get('since', '')
    job = _JOBS.get(key)
    if job:
        if job['status'] == 'running' and time.time() - job['t'] > 240:
            return JsonResponse({'status': 'error', 'error': '생성 시간이 너무 오래 걸립니다. 다시 시도해 주세요.'})
        return JsonResponse({'status': job['status'], 'error': job['error']})
    # 다른 서버 프로세스가 처리한 경우: 시트에 새로 저장됐는지로 판단
    try:
        r = _cached_reports(force=True).get(key)
        if r and r['created'] >= since:
            return JsonResponse({'status': 'done', 'error': ''})
    except Exception:
        pass
    return JsonResponse({'status': 'running', 'error': ''})


# ── View ────────────────────────────────────────────────────────

def _period_key(class_name, start, end):
    return f'기간|{class_name}|{start}~{end}'


def _student_key(student_id):
    return f'학생|{student_id}'


def teacher_journal(request):
    """교사용 AI 수업 리포트: 기간 분석 / 학생 누적 기록"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    P = request.POST if request.method == 'POST' else request.GET
    mode = P.get('mode') if P.get('mode') in ('period', 'student') else 'period'
    sel_class = P.get('class') if P.get('class') in CLASS_ORDER else CLASS_ORDER[0]
    today = datetime.now().date()
    today_str = today.strftime('%Y-%m-%d')

    error = message = None
    rows, reports = [], {}
    is_post = request.method == 'POST'
    try:
        rows = _cached_feedback_rows(force=is_post)
        reports = _cached_reports(force=is_post)
    except Exception as e:
        _JOURNAL_CACHE['ws'] = None
        _SHEET_CACHE['sheet'] = None
        error = f'구글 시트 불러오기 오류: {e}'
    by_lesson = _feedback_by_lesson(rows)

    ctx = {
        'mode': mode, 'all_classes': CLASS_ORDER, 'sel_class': sel_class,
        'note': '', 'body': '', 'saved_at': '',
    }

    # ── 처리할 대상 결정 ──
    if mode == 'period':
        class_lessons = sorted((l for l in LESSONS if l['class'] == sel_class), key=lambda l: l['date'])
        first_date = class_lessons[0]['date'] if class_lessons else today_str
        def _valid(d):
            try:
                datetime.strptime(d or '', '%Y-%m-%d')
                return True
            except ValueError:
                return False
        start = P.get('start') if _valid(P.get('start')) else (today - timedelta(days=13)).strftime('%Y-%m-%d')
        end = P.get('end') if _valid(P.get('end')) else today_str
        if start > end:
            start, end = end, start
        stats = _period_stats(by_lesson, sel_class, start, end)
        key = _period_key(sel_class, start, end)
        ctx.update({
            'start': start, 'end': end, 'stats': stats,
            'quick': [
                ('최근 1주', (today - timedelta(days=6)).strftime('%Y-%m-%d'), today_str),
                ('최근 2주', (today - timedelta(days=13)).strftime('%Y-%m-%d'), today_str),
                ('최근 4주', (today - timedelta(days=27)).strftime('%Y-%m-%d'), today_str),
                ('학기 전체', first_date, today_str),
            ],
            'can_generate': stats['held'] >= 1,
        })
        kind, target = '기간분석', f'{start}~{end}'
    else:
        code = _CLASS_NAME_TO_CODE.get(sel_class, '')
        counts, names = defaultdict(int), {}
        for title, subs in by_lesson.items():
            for sid, r in subs.items():
                if sid.startswith(code):
                    counts[sid] += 1
                    if r['name']:
                        names[sid] = r['name']
        students = [{'student_id': sid, 'num': int(sid[3:]), 'name': names.get(sid, ''),
                     'count': counts.get(sid, 0), 'has_report': _student_key(sid) in reports}
                    for sid in sorted(x for x in _VALID_IDS if x.startswith(code))]
        sid = P.get('student', '')
        sel_student = next((s for s in students if s['student_id'] == sid), None)
        ctx['students'] = students
        ctx['sel_student'] = sel_student
        ctx['can_generate'] = bool(sel_student and sel_student['count'] >= 2)
        key = _student_key(sid) if sel_student else None
        kind, target = '학생누적', (f"{sid} {sel_student['name']}".strip() if sel_student else '')

    # ── 생성 / 저장 ──
    if is_post and key and not error:
        action = P.get('action')
        note = P.get('note', '').strip()[:500]
        ctx['note'] = note
        if action == 'generate' and ctx['can_generate']:
            if mode == 'period':
                prompt = _period_prompt(sel_class, ctx['start'], ctx['end'], ctx['stats'], by_lesson, note)
            else:
                _, records, praised = _student_records(rows, sid)
                prompt = _student_prompt(sel_class, records, praised, note)
            ctx['body'] = P.get('body', '')
            if _JOBS.get(key, {}).get('status') != 'running':
                ctx['job_since'] = _start_job(key, prompt, kind, sel_class, target, note)
            else:
                ctx['job_since'] = _JOBS[key]['started']
            ctx['job_key'] = key
        elif action == 'save':
            body = P.get('body', '').strip()
            ctx['body'] = body
            if not body:
                error = '저장할 내용이 비어 있습니다.'
            else:
                try:
                    _report_upsert(kind, sel_class, target, key, note, body, False)
                    message = '수정한 내용을 저장했습니다.'
                except Exception as e:
                    error = f'시트 저장 오류: {e}'
        try:
            reports = _cached_reports()
        except Exception:
            pass
    elif key and key in reports:
        ctx['note'], ctx['body'] = reports[key]['note'], reports[key]['body']
    if key and key in reports:
        ctx['saved_at'] = reports[key]['updated']

    # 저장된 기간 분석 목록 (이 반)
    ctx['saved_periods'] = sorted(
        [r for r in reports.values() if r['kind'] == '기간분석' and r['class_name'] == sel_class],
        key=lambda r: r['target'], reverse=True)
    ctx['report_count'] = sum(1 for r in reports.values() if r['class_name'] == sel_class)
    if not is_post and P.get('done') == '1' and ctx['body']:
        message = 'AI 초안을 만들어 저장했습니다. 확인하고 필요한 부분을 고친 뒤 다시 저장하세요.'
    # 생성 완료 후 돌아올 주소
    from urllib.parse import urlencode
    back = {'mode': mode, 'class': sel_class, 'done': '1'}
    if mode == 'period':
        back.update(start=ctx['start'], end=ctx['end'])
    elif ctx.get('sel_student'):
        back['student'] = ctx['sel_student']['student_id']
    ctx['back_url'] = '?' + urlencode(back)
    ctx.update({'error': error, 'message': message})
    return render(request, 'feedback/teacher_journal.html', ctx)


def teacher_journal_excel(request):
    """교사용: 저장된 AI 리포트 엑셀 다운로드 (?class=1반 으로 반별 필터)"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    filter_class = request.GET.get('class', '')
    try:
        reports = list(_cached_reports(force=True).values())
    except Exception as e:
        return HttpResponse(f'구글 시트 불러오기 오류: {e}', status=500)
    if filter_class:
        reports = [r for r in reports if r['class_name'] == filter_class]

    def rank(r):
        cr = CLASS_ORDER.index(r['class_name']) if r['class_name'] in CLASS_ORDER else 99
        return (cr, r['target'])

    wb = Workbook()
    wb.remove(wb.active)
    for kind, title, widths in [('기간분석', '기간 분석', [7, 24, 25, 90, 17]),
                                ('학생누적', '학생 누적 기록', [7, 16, 25, 90, 17])]:
        ws = wb.create_sheet(title)
        ws.append(['반', '기간' if kind == '기간분석' else '학생', '교사메모', '내용', '최종수정'])
        for c in ws[1]:
            c.font = Font(bold=True, color='FFFFFF')
            c.fill = PatternFill('solid', fgColor='2F5496')
            c.alignment = Alignment(horizontal='center', vertical='center')
        for r in sorted((x for x in reports if x['kind'] == kind), key=rank):
            ws.append([r['class_name'], r['target'], r['note'], r['body'], r['updated']])
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical='top')

    buf = io.BytesIO()
    wb.save(buf)
    from urllib.parse import quote
    fname = f"AI리포트_{filter_class or '전체'}_{datetime.now().strftime('%Y%m%d')}.xlsx"
    resp = HttpResponse(buf.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f"attachment; filename*=UTF-8''{quote(fname)}"
    return resp


# ═══════════════════════════════════════════════════════════════
#  매일방탈출  (Daily Escape-Room Quiz / Ranking)
#  - 수업 시작 전, 학생이 전 차시 복습 문제 3개를 풀고 "탈출"
#  - 순위 기준: 탈출시간(초) + 힌트 1회당 페널티(초) = 최종시간(초), 낮을수록 상위
#  - 구글 시트에 기록 저장 (Render 재시작에도 데이터 유지 — 워드클라우드와 동일 방식)
# ═══════════════════════════════════════════════════════════════

_ESCAPE_SHEET_NAME = '방탈출'
_ESCAPE_HINT_PENALTY_SEC = 20   # 힌트 1회당 추가되는 페널티(초)
_ESCAPE_WRONG_PENALTY_SEC = 15  # 오답 1회당 추가되는 페널티(초)

# 방탈출 문제 생성에 쓰는 AI 모델. 단순 추출형 작업(지도서 원문 → 4지선다)이라
# 저렴한 모델로도 충분하고, 반/과목이 늘어나도 비용 부담이 거의 없도록 가장 저렴한 모델을 사용.
_ESCAPE_AI_MODEL = 'claude-haiku-5-5'

# 지도서 범위 텍스트(QuizSet.range_text)는 일반 SQLite DB에 있어서 Render 무료 티어
# 재시작/재배포마다 사라질 수 있음. 구글시트에 미러링해 두고, DB가 비어 있으면 여기서 읽는다.
_GUIDE_SHEET_NAME = '지도서원문'

# AI 출제에 쓸 "최근 피드백" 신호가 충분한지 판단하는 기준
_ESCAPE_FEEDBACK_MIN_STUDENTS = 5     # 최근 2~3차시 합쳐서 이 인원 미만이면 피드백 신호 사용 안 함
_ESCAPE_FEEDBACK_MIN_CHARS    = 80    # 어려움·심화질문 텍스트를 합쳐 이 길이 미만이면 사용 안 함

# 폴백(fallback) 문제 세트: AI 출제가 불가능하거나 실패할 때 항상 이걸로 대체됨
# (지도서 데이터가 없거나, API 키가 없거나, 생성 결과 형식이 깨졌을 때 등)
_ESCAPE_FALLBACK_QUESTIONS = [
    {
        'topic': '함수와 라이브러리',
        'q': "다음 중 '함수'를 사용하는 가장 큰 이유로 가장 알맞은 것은?",
        'choices': [
            '프로그램의 실행 속도를 항상 더 빠르게 만들기 위해',
            '반복되는 코드를 한 번만 작성하고 여러 번 재사용하기 위해',
            '변수의 자료형을 자동으로 바꾸기 위해',
            '프로그램을 반드시 여러 파일로 나누기 위해',
        ],
        'answer': 1,
        'hint': '같은 코드를 여러 번 복사-붙여넣기 하지 않으려면 어떻게 해야 할까요?',
    },
    {
        'topic': '함수와 라이브러리',
        'q': "파이썬에서 이미 만들어져 있는 기능(함수)들을 묶어 놓은 파일을 가져와 쓸 때 사용하는 명령어는?",
        'choices': ['def', 'return', 'import', 'print'],
        'answer': 2,
        'hint': "'라이브러리(모듈)를 가져온다'는 뜻의 영어 단어를 떠올려 보세요.",
    },
    {
        'topic': '지역변수와 전역변수',
        'q': "함수 안에서만 선언되어, 그 함수 밖에서는 사용할 수 없는 변수를 무엇이라 하나요?",
        'choices': ['전역변수', '지역변수', '상수', '매개변수'],
        'answer': 1,
        'hint': "'지역(地域)'이라는 한자의 뜻처럼, 특정 '구역'에서만 쓸 수 있는 변수입니다.",
    },
]

# 생성된 문제는 (반, 날짜) 단위로 캐시 — 같은 날 같은 반 학생은 모두 같은 3문제를 품
_ESCAPE_DAILY_CACHE = {}


def _escape_recent_lessons(class_name, n=3):
    """해당 반의 '오늘' 이전에 이미 진행된 최근 n개 차시를 날짜 오름차순으로 반환."""
    today_str = datetime.now().strftime('%Y-%m-%d')
    lessons = [l for l in LESSONS if l['class'] == class_name and l['date'] < today_str]
    lessons.sort(key=lambda l: l['date'])
    return lessons[-n:]


def _escape_feedback_signal(class_name, lessons):
    """최근 차시들에 대한 그 반 학생들의 '어려움'·'심화질문' 피드백을 모아 반환.
    반환값: (합쳐진 텍스트, 응답한 학생 수)
    """
    if not lessons:
        return '', 0
    titles = {l['title'] for l in lessons}
    try:
        sheet = get_sheet()
        rows = sheet.get_all_values()[1:]
    except Exception as e:
        print(f"방탈출 피드백 신호 읽기 오류: {e}")
        return '', 0

    texts = []
    seen_students = set()
    for r in rows:
        # 실제 시트 레이아웃: [1]=수업명, [2]=학번, [6]=문제해결(어려움), [8]=심화학습
        if len(r) < 9 or r[1] not in titles:
            continue
        problem = (r[6] or '').strip()
        deep    = (r[8] or '').strip()
        if problem:
            texts.append(f"- (어려웠던 점) {problem}")
        if deep:
            texts.append(f"- (더 알고 싶은 점) {deep}")
        if problem or deep:
            seen_students.add(r[2])

    return '\n'.join(texts), len(seen_students)


def _guide_sheet():
    """지도서 원문 미러링 탭 반환. 없으면 헤더까지 만들어서 생성."""
    ss = get_sheet().spreadsheet
    try:
        return ss.worksheet(_GUIDE_SHEET_NAME)
    except Exception:
        ws = ss.add_worksheet(title=_GUIDE_SHEET_NAME, rows=200, cols=5)
        ws.append_row(['차시', '제목', '주제', '페이지', '원문'])
        return ws


def _guide_mirror_save(chapter_num, title, topic, range_pages, range_text):
    """QuizSet 저장/수정 시 지도서 원문을 시트에도 복사(업서트). 실패해도 본 기능엔 영향 없음."""
    def job():
        try:
            ws = _guide_sheet()
            values = ws.get_all_values()
            row_idx = None
            for i, r in enumerate(values[1:], start=2):
                if r and r[0] == str(chapter_num):
                    row_idx = i
                    break
            row = [str(chapter_num), title, topic, (range_pages or ''), (range_text or '')[:5000]]
            if row_idx:
                ws.update(f'A{row_idx}:E{row_idx}', [row])
            else:
                ws.append_row(row)
        except Exception as e:
            print(f"지도서 원문 시트 미러링 오류: {e}")
    threading.Thread(target=job, daemon=True).start()


_GUIDE_MIRROR_CACHE = {'data': None, 'at': 0}


def _guide_mirror_load_all():
    """시트에 미러링된 지도서 원문 전체를
    {차시번호: {'title':.., 'range_pages':.., 'range_text':..}}로 반환.
    5분 캐시 (재시작마다 QuizSet DB가 비어도 매 요청마다 시트를 읽지 않도록)."""
    import time
    if _GUIDE_MIRROR_CACHE['data'] is not None and time.time() - _GUIDE_MIRROR_CACHE['at'] < 300:
        return _GUIDE_MIRROR_CACHE['data']
    out = {}
    try:
        rows = _guide_sheet().get_all_values()[1:]
        for r in rows:
            if len(r) < 5:
                continue
            try:
                out[int(r[0])] = {'title': r[1], 'range_pages': r[3], 'range_text': r[4]}
            except ValueError:
                continue
    except Exception as e:
        print(f"지도서 원문 시트 읽기 오류: {e}")
    _GUIDE_MIRROR_CACHE['data'], _GUIDE_MIRROR_CACHE['at'] = out, time.time()
    return out


# ═══════════════════════════════════════════════════════════════
#  학기 전체 지도서 PDF → 페이지별 원문 저장 (방탈출 전용)
#  - 차시별 수동 등록(quiz_generate/QuizSet) 대신, 학기 초 PDF 한 번 업로드하면
#    학생이 적어낸 "오늘 배운 페이지"로 바로 매칭해서 쓸 수 있도록 페이지 단위로 저장.
#  - SQLite DB는 Render 재시작마다 사라지므로 애초에 DB를 거치지 않고
#    구글시트에만 직접 저장(= 항상 durable).
# ═══════════════════════════════════════════════════════════════
_GUIDE_PAGES_SHEET_NAME = '지도서페이지'

_GUIDE_PDF_IMPORT_PROGRESS = {'running': False, 'done': 0, 'total': 0, 'name': '', 'error': '',
                              'saved': 0, 'finished_at': ''}


def _guide_pages_sheet():
    """지도서 페이지별 원문 탭 반환. 없으면 헤더까지 만들어서 생성."""
    ss = get_sheet().spreadsheet
    try:
        return ss.worksheet(_GUIDE_PAGES_SHEET_NAME)
    except Exception:
        ws = ss.add_worksheet(title=_GUIDE_PAGES_SHEET_NAME, rows=500, cols=2)
        ws.append_row(['페이지', '원문'])
        return ws


_GUIDE_PAGES_CACHE = {'data': None, 'at': 0}


def _guide_pages_load_all():
    """{페이지번호: 원문} 전체 반환. 5분 캐시."""
    import time
    if _GUIDE_PAGES_CACHE['data'] is not None and time.time() - _GUIDE_PAGES_CACHE['at'] < 300:
        return _GUIDE_PAGES_CACHE['data']
    out = {}
    try:
        rows = _guide_pages_sheet().get_all_values()[1:]
        for r in rows:
            if len(r) < 2:
                continue
            try:
                out[int(r[0])] = r[1]
            except ValueError:
                continue
    except Exception as e:
        print(f"지도서 페이지 시트 읽기 오류: {e}", flush=True)
    _GUIDE_PAGES_CACHE['data'], _GUIDE_PAGES_CACHE['at'] = out, time.time()
    return out


def _guide_pages_save_all(page_dict):
    """{페이지번호: 원문} 전체를 시트에 한 번에 덮어쓰기."""
    try:
        ws = _guide_pages_sheet()
        ws.clear()
        rows = [['페이지', '원문']]
        for num in sorted(page_dict.keys()):
            rows.append([str(num), page_dict[num][:40000]])  # 셀당 5만자 제한 여유
        ws.update('A1', rows)
        _GUIDE_PAGES_CACHE['data'], _GUIDE_PAGES_CACHE['at'] = dict(page_dict), 0
    except Exception as e:
        print(f"지도서 페이지 시트 저장 오류: {e}", flush=True)
        raise


def _guide_pages_upsert(new_pages):
    """{페이지번호: 원문} 일부를 기존 저장분과 합쳐서 저장(배치 단위 중간 저장용).
    Render 인스턴스가 처리 도중 재시작돼도 이미 처리된 페이지는 보존하기 위함
    (전체를 끝까지 메모리에만 들고 있다가 맨 마지막에 한 번만 저장하면, 중간에
    프로세스가 죽을 경우 그동안 처리한 내용이 통째로 사라짐)."""
    import time
    _GUIDE_PAGES_CACHE['data'], _GUIDE_PAGES_CACHE['at'] = None, 0  # 캐시 무시하고 최신 상태 강제 재조회
    existing = _guide_pages_load_all()
    merged = dict(existing)
    merged.update(new_pages)
    _guide_pages_save_all(merged)
    return merged


def _guide_pages_text_for_range(start, end):
    """페이지 범위(start~end)에 겹치는 저장된 원문들을 이어붙여 반환. 없으면 빈 문자열."""
    pages = _guide_pages_load_all()
    parts = []
    for num in sorted(pages.keys()):
        if start <= num <= end:
            parts.append(pages[num])
    return '\n\n'.join(parts)


_GUIDE_PDF_CHUNK_PAGES = 3            # Claude에게 한 번에 보여줄 페이지 수
_GUIDE_PDF_MAX_BYTES = 40 * 1024 * 1024  # 무료 서버 메모리(512MB) 보호용 업로드 상한


def _clean_pdf_chunk_with_claude(chunk_bytes, first_book_page, n_pages):
    """PDF 조각(몇 페이지)을 Claude에게 그대로 보여주고 '개념 설명'만 정리받음.
    스캔(이미지) PDF도 Claude가 페이지를 직접 보고 읽으므로 글자 데이터가 없어도 됨.
    first_book_page: 이 조각의 첫 페이지가 교과서 몇 페이지인지
    반환: {교과서페이지번호: 정리된_텍스트}. 실패 시 예외를 그대로 올림(호출부에서 로그)."""
    api_key = os.environ.get('ANTHROPIC_API_KEY', '')
    if not api_key:
        raise RuntimeError('ANTHROPIC_API_KEY가 설정되어 있지 않습니다.')
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)

    mapping = ', '.join(f'{i}번째 페이지 = 교과서 {first_book_page + i - 1}쪽'
                        for i in range(1, n_pages + 1))
    prompt = f"""첨부한 PDF는 고등학교 정보 교과 지도서의 일부이며 총 {n_pages}페이지입니다.
({mapping})

각 페이지에서 '학생이 이해해야 할 개념 설명' 내용만 골라 문장으로 정리해 주세요.
그림·도표에 담긴 개념 설명은 글로 풀어서 포함하되, 다음은 모두 제외하세요:
표지/머리말, 목차, 지도 방법·수업 진행 안내, 평가 기준·채점표, 저작권 표시, 쪽 번호.
설명할 개념이 거의 없는 페이지는 text를 빈 문자열로 두세요.

아래 JSON 형식으로만 응답하세요(설명 없이). index는 첨부 PDF 안에서의 순서(1부터)입니다:
{{"pages": [{{"index": 1, "text": "정리된 설명"}}]}}"""

    msg = client.messages.create(
        model=_ESCAPE_AI_MODEL,
        max_tokens=8000,
        output_config={'effort': 'low'},
        messages=[{'role': 'user', 'content': [
            {'type': 'document', 'source': {
                'type': 'base64',
                'media_type': 'application/pdf',
                'data': base64.standard_b64encode(chunk_bytes).decode('ascii'),
            }},
            {'type': 'text', 'text': prompt},
        ]}],
        timeout=120.0,
    )
    raw = next((b.text for b in msg.content if getattr(b, 'type', None) == 'text'), '')
    m = re.search(r'\{[\s\S]*\}', raw)
    if not m:
        raise ValueError(f'Claude 응답에서 JSON을 찾지 못함: {raw[:200]}')
    data = json.loads(m.group())
    result = {}
    for item in data.get('pages', []):
        try:
            idx = int(item.get('index'))
        except Exception:
            continue
        if not 1 <= idx <= n_pages:
            continue
        text = str(item.get('text', '')).strip()
        if text:
            result[first_book_page + idx - 1] = text
    return result


def _import_guide_pdf_background(pdf_bytes, page_offset, name):
    """PDF를 몇 페이지씩 잘라(pypdf) Claude에게 직접 보여주고, 조각이 끝날 때마다 바로 시트에 저장.
    - pdfplumber 글자 추출 방식은 스캔(이미지) 지도서에서 0자만 나오고, 페이지당 10초 이상 걸리며
      메모리를 많이 써서 무료 서버가 재시작되는 문제가 있어 교체함.
    - pypdf로 자르는 작업은 이미지를 풀지 않아서 빠르고 가벼움.
    - 조각마다 바로 저장하므로 중간에 서버가 재시작돼도 처리된 페이지는 남음."""
    import time
    from pypdf import PdfReader, PdfWriter
    prog = _GUIDE_PDF_IMPORT_PROGRESS
    print(f"[지도서 PDF] 시작: {name} ({len(pdf_bytes):,} bytes, 보정값 {page_offset})", flush=True)
    saved_count = 0
    last_error = ''
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        total = len(reader.pages)
        prog.update({'running': True, 'done': 0, 'total': total, 'name': name, 'error': ''})
        print(f"[지도서 PDF] 총 {total}페이지, {_GUIDE_PDF_CHUNK_PAGES}페이지씩 처리", flush=True)

        for start in range(0, total, _GUIDE_PDF_CHUNK_PAGES):
            end = min(start + _GUIDE_PDF_CHUNK_PAGES, total)
            first_book_page = start + 1 + page_offset
            label = f"PDF {start + 1}~{end}쪽(교과서 {first_book_page}~{end + page_offset}쪽)"
            try:
                writer = PdfWriter()
                for idx in range(start, end):
                    writer.add_page(reader.pages[idx])
                buf = io.BytesIO()
                writer.write(buf)
                chunk = buf.getvalue()
                cleaned = _clean_pdf_chunk_with_claude(chunk, first_book_page, end - start)
                if cleaned:
                    saved_count = len(_guide_pages_upsert(cleaned))
                    prog['saved'] = saved_count
                print(f"[지도서 PDF] {label} 완료: 내용 있는 페이지 {len(cleaned)}개, 누적 저장 {saved_count}개", flush=True)
            except Exception as e:
                last_error = f"{label}: {e}"
                print(f"[지도서 PDF] {label} 오류: {e}", flush=True)
            prog['done'] = end
            time.sleep(1)  # API 순간 과다호출(레이트리밋) 방지

        if saved_count:
            prog['error'] = ''
        else:
            prog['error'] = last_error or '추출된 내용이 없습니다. PDF 내용을 확인해주세요.'
        print(f"[지도서 PDF] 전체 완료: 누적 저장 {saved_count}페이지", flush=True)
    except Exception as e:
        print(f"[지도서 PDF] 가져오기 오류: {e}", flush=True)
        prog['error'] = str(e)
    finally:
        from zoneinfo import ZoneInfo
        prog['finished_at'] = datetime.now(ZoneInfo('Asia/Seoul')).strftime('%m/%d %H:%M')
        prog['running'] = False


def _parse_page_range(text):
    """'45-52', '45~52', 'p.45', '45,46' 등 자유 서식에서 (시작, 끝) 페이지를 추출.
    숫자를 못 찾으면 None."""
    if not text:
        return None
    nums = [int(x) for x in re.findall(r'\d+', str(text))]
    if not nums:
        return None
    return (min(nums), max(nums))


def _escape_lesson_page_range(lesson_title):
    """그 차시(lesson_title)에 대해 학생들이 적어낸 '오늘 배운 교과서 페이지'를 모아
    가장 많이 나온 페이지 범위를 대표값으로 반환. 데이터 없으면 None.
    (실제 피드백 시트 K열[10] = pages)
    """
    try:
        rows = get_sheet().get_all_values()[1:]
    except Exception as e:
        print(f"페이지 신호 읽기 오류: {e}")
        return None

    ranges = []
    for r in rows:
        if len(r) < 11 or r[1] != lesson_title:
            continue
        pr = _parse_page_range(r[10])
        if pr:
            ranges.append(pr)
    if not ranges:
        return None

    from collections import Counter
    common_start, _ = Counter(r[0] for r in ranges).most_common(1)[0]
    matching = [r for r in ranges if r[0] == common_start]
    return (common_start, max(r[1] for r in matching))


def _escape_match_chapter_by_pages(page_range, qsets_by_num, mirror):
    """(시작,끝) 페이지 범위와 가장 많이 겹치는 지도서 차시 번호 반환. 못 찾으면 None."""
    if not page_range:
        return None
    start, end = page_range
    best, best_overlap = None, 0
    for num, qs in qsets_by_num.items():
        pr = _parse_page_range(qs.range_pages)
        if not pr:
            continue
        overlap = min(end, pr[1]) - max(start, pr[0])
        if overlap > best_overlap:
            best_overlap, best = overlap, num
    if best is not None:
        return best
    for num, info in mirror.items():
        pr = _parse_page_range(info.get('range_pages', ''))
        if not pr:
            continue
        overlap = min(end, pr[1]) - max(start, pr[0])
        if overlap > best_overlap:
            best_overlap, best = overlap, num
    return best


def _escape_textbook_context(lessons, max_chars=6000):
    """최근 차시들의 지도서 원문을 모아 반환.

    소스 우선순위 (차시별로 각각 결정):
    1) 학기 전체 지도서 PDF를 페이지 단위로 저장해둔 것 (_guide_pages_text_for_range)
       — 그 수업에 학생들이 적어낸 '오늘 배운 교과서 페이지'로 바로 조회. 가장 정확.
    2) 위에서 못 찾으면 기존 방식: 페이지로 차시번호 추정 → QuizSet(DB)/구글시트 미러
       (지도서원문 탭)에서 그 차시에 수동 등록된 내용을 찾음
    3) 그래도 없으면 "그 반의 n번째 수업 = 지도서 n차시"라는 예전 추정으로 폴백
    """
    if not lessons:
        return ''

    parts = []
    need_chapter_lookup = []  # (lesson, page_range) — 1번에서 못 찾은 것들만 2)로 넘김

    for l in lessons:
        page_range = _escape_lesson_page_range(l['title'])
        body = ''
        if page_range:
            body = _guide_pages_text_for_range(page_range[0], page_range[1])
        if body:
            parts.append(f"[{l['title']} · p.{page_range[0]}-{page_range[1]}]\n{body}")
        else:
            need_chapter_lookup.append((l, page_range))

    if need_chapter_lookup:
        all_qsets = {qs.chapter_num: qs for qs in QuizSet.objects.exclude(range_text='')}
        mirror = _guide_mirror_load_all()
        chapter_nums = []
        for l, page_range in need_chapter_lookup:
            matched = _escape_match_chapter_by_pages(page_range, all_qsets, mirror)
            chapter_nums.append(matched if matched is not None else l['id'] % 100)
        for num in sorted(set(chapter_nums)):
            qs = all_qsets.get(num)
            title, body = '', ''
            if qs and (qs.range_text or '').strip():
                title, body = qs.title, qs.range_text.strip()
            else:
                m = mirror.get(num)
                if m and (m.get('range_text') or '').strip():
                    title, body = m.get('title', f'{num}차시'), m['range_text'].strip()
            if body:
                parts.append(f"[{title}]\n{body}")

    return '\n\n'.join(parts)[:max_chars]


def _escape_parse_ai_questions(raw_text):
    """Claude 응답에서 JSON 배열을 추출·검증. 실패하거나 형식이 안 맞으면 None."""
    m = re.search(r'\[[\s\S]*\]', raw_text)
    if not m:
        return None
    try:
        data = json.loads(m.group())
    except Exception:
        return None
    valid = []
    for item in data:
        if not isinstance(item, dict):
            continue
        if not all(k in item for k in ('topic', 'q', 'choices', 'answer', 'hint')):
            continue
        choices = item['choices']
        answer = item['answer']
        if not isinstance(choices, list) or len(choices) != 4:
            continue
        if not isinstance(answer, int) or not (0 <= answer < 4):
            continue
        valid.append({
            'topic': str(item['topic'])[:60], 'q': str(item['q']),
            'choices': [str(c) for c in choices], 'answer': answer,
            'hint': str(item['hint']),
        })
    return valid if len(valid) == 3 else None


_ESCAPE_MODE_FEEDBACK = '피드백반영'   # 지도서 + 학생 피드백(어려움·궁금증)으로 출제 개념 선정
_ESCAPE_MODE_GUIDE    = '지도서만'     # 피드백 신호 부족 → 지도서만으로 출제
_ESCAPE_MODE_FALLBACK = '폴백'         # AI 출제 실패/데이터 없음 → 고정 문제


def _escape_generate_questions(class_name):
    """_escape_generate_questions_with_mode()의 문제 목록만 돌려주는 호환용 래퍼."""
    return _escape_generate_questions_with_mode(class_name)[0]


def _escape_generate_questions_with_mode(class_name):
    """해당 반의 '오늘의 방탈출' 3문제를 생성. 반환: (문제 목록, 출제방식, 근거 차시 제목들)
    지도서 원문(정답 근거) + 최근 2~3차시 학생 피드백(출제 우선순위 힌트)을 함께 사용.
    피드백 신호가 부족하거나, 지도서 데이터가 없거나, API 호출이 실패하면
    조용히 폴백 문제 세트로 대체한다 (절대 빈 화면이 뜨지 않도록).
    """
    lesson_titles = ''
    try:
        lessons = _escape_recent_lessons(class_name, n=3)
        lesson_titles = ', '.join(l['title'] for l in lessons)
        textbook = _escape_textbook_context(lessons)
        if not textbook:
            return list(_ESCAPE_FALLBACK_QUESTIONS), _ESCAPE_MODE_FALLBACK, lesson_titles

        api_key = os.environ.get('ANTHROPIC_API_KEY', '')
        if not api_key:
            return list(_ESCAPE_FALLBACK_QUESTIONS), _ESCAPE_MODE_FALLBACK, lesson_titles

        feedback_text, n_students = _escape_feedback_signal(class_name, lessons)
        use_feedback = (n_students >= _ESCAPE_FEEDBACK_MIN_STUDENTS
                         and len(feedback_text) >= _ESCAPE_FEEDBACK_MIN_CHARS)

        import anthropic
        client = anthropic.Anthropic(api_key=api_key)

        prompt = f"""당신은 고등학교 정보 교과 교사입니다.
아래는 {class_name}의 최근 수업({lesson_titles}) 지도서 원문입니다. 이 내용을 '정답의 유일한 근거'로 삼아
수업 시작 전 복습용 4지선다 객관식 문제 정확히 3개를 만들어 주세요.

--- 지도서 원문 ---
{textbook}
---

요구사항:
- 반드시 지도서 원문에 명시된 내용만으로 정답·보기를 구성하세요 (원문에 없는 내용 추측·창작 금지)
- 선택지 4개 중 정답은 1개, 오답 3개는 그럴듯하지만 명확히 틀리게 만드세요
- 힌트(hint)는 정답을 직접 말하지 않으면서 생각할 방향을 알려주는 1문장
- topic은 해당 문제가 다루는 개념 이름(짧게)
"""
        if use_feedback:
            prompt += f"""
--- 참고: 이 반 학생들이 최근 수업에서 어려워하거나 궁금해한 점 ---
{feedback_text[:3000]}
---
위 내용은 '어떤 개념을 우선 출제할지' 정하는 참고 자료로만 쓰세요. 정답·보기는 반드시 지도서 원문에만 근거하세요.
"""

        prompt += """
아래 JSON 배열 형식으로만 응답하세요 (설명·마크다운 없이):
[
  {"topic": "개념명", "q": "문제 전문", "choices": ["보기1","보기2","보기3","보기4"], "answer": 0, "hint": "힌트 1문장"}
]"""

        msg = client.messages.create(
            model=_ESCAPE_AI_MODEL,
            max_tokens=2048,
            output_config={'effort': 'low'},  # 단순 추출형 작업이라 생각 시간을 줄여 응답 속도 확보
            messages=[{'role': 'user', 'content': prompt}],
        )
        raw = next((b.text for b in msg.content if getattr(b, 'type', None) == 'text'), '')
        parsed = _escape_parse_ai_questions(raw)
        if parsed:
            mode = _ESCAPE_MODE_FEEDBACK if use_feedback else _ESCAPE_MODE_GUIDE
            return parsed, mode, lesson_titles
    except Exception as e:
        print(f"방탈출 문제 생성 오류: {e}")

    return list(_ESCAPE_FALLBACK_QUESTIONS), _ESCAPE_MODE_FALLBACK, lesson_titles


# ── 연구용 기록: 그날 출제된 문제 세트를 시트에 남긴다 ──────────────────────
# 서버 메모리 캐시만 쓰면 Render 재시작 시 문제가 사라지고 같은 날 다른 문제가 다시 생성돼
# "그날 무슨 문제를 풀었는지" 분석할 수 없으므로, 생성 즉시 '방탈출문제' 탭에 저장하고
# 캐시가 비면 시트에서 그날 세트를 다시 읽어 온다.
_ESCAPE_QSET_SHEET_NAME = '방탈출문제'
_ESCAPE_QSET_HEADER = ['생성시각(KST)', '날짜', '반', '세트ID', '출제방식', '근거차시',
                       '문항', '개념', '문제', '보기1', '보기2', '보기3', '보기4', '정답(1~4)', '힌트']


def _escape_qset_sheet():
    ss = get_sheet().spreadsheet
    try:
        return ss.worksheet(_ESCAPE_QSET_SHEET_NAME)
    except Exception:
        ws = ss.add_worksheet(title=_ESCAPE_QSET_SHEET_NAME, rows=2000, cols=len(_ESCAPE_QSET_HEADER))
        ws.append_row(_ESCAPE_QSET_HEADER)
        return ws


def _escape_qset_save(today, class_name, set_id, mode, lesson_titles, questions):
    """문제 세트 3행 기록 (백그라운드)."""
    stamp = _kst_now().strftime('%Y-%m-%d %H:%M:%S')
    rows = []
    for i, q in enumerate(questions, 1):
        ch = list(q.get('choices', [])) + [''] * 4
        rows.append([stamp, today, class_name, set_id, mode, lesson_titles, i,
                     q.get('topic', ''), q.get('q', ''), ch[0], ch[1], ch[2], ch[3],
                     int(q.get('answer', 0)) + 1, q.get('hint', '')])

    def job():
        try:
            _escape_qset_sheet().append_rows(rows)
        except Exception as e:
            print(f"방탈출 문제 세트 저장 오류: {e}", flush=True)
    threading.Thread(target=job, daemon=True).start()


def _escape_qset_load(today, class_name):
    """시트에서 오늘·이 반의 가장 최근 세트를 읽어 캐시 형식으로 반환. 없으면 None."""
    try:
        values = _escape_qset_sheet().get_all_values()[1:]
    except Exception as e:
        print(f"방탈출 문제 세트 읽기 오류: {e}", flush=True)
        return None
    rows = [r for r in values if len(r) >= 15 and r[1] == today and r[2] == class_name]
    if not rows:
        return None
    last_id = rows[-1][3]
    rows = sorted((r for r in rows if r[3] == last_id), key=lambda r: int(r[6] or 0))
    try:
        questions = [{'topic': r[7], 'q': r[8], 'choices': [r[9], r[10], r[11], r[12]],
                      'answer': int(r[13]) - 1, 'hint': r[14]} for r in rows]
    except ValueError:
        return None
    if len(questions) != 3:
        return None
    return {'set_id': last_id, 'mode': rows[0][4], 'lessons': rows[0][5], 'questions': questions}


def _escape_get_daily_set(class_name, force=False):
    """오늘·이 반의 문제 세트 {'set_id','mode','lessons','questions'}.
    순서: 메모리 캐시 → 시트(재시작 대비) → 새로 생성(+시트 기록). force=True면 항상 새로 생성."""
    today = _kst_today_str()
    key = f"{class_name}|{today}"
    if not force:
        cached = _ESCAPE_DAILY_CACHE.get(key)
        if cached:
            return cached
        loaded = _escape_qset_load(today, class_name)
        if loaded:
            _ESCAPE_DAILY_CACHE[key] = loaded
            return loaded
    questions, mode, lesson_titles = _escape_generate_questions_with_mode(class_name)
    set_id = f"{today.replace('-', '')}-{class_name.replace('반', '')}-{_kst_now().strftime('%H%M%S')}"
    entry = {'set_id': set_id, 'mode': mode, 'lessons': lesson_titles, 'questions': questions}
    _ESCAPE_DAILY_CACHE[key] = entry
    _escape_qset_save(today, class_name, set_id, mode, lesson_titles, questions)
    return entry


def _escape_get_daily_questions(class_name):
    """오늘·이 반의 3문제(목록만)."""
    return _escape_get_daily_set(class_name)['questions']


def _escape_sheet():
    """방탈출 전용 탭 반환. 없으면 헤더까지 만들어서 생성."""
    ss = get_sheet().spreadsheet
    try:
        return ss.worksheet(_ESCAPE_SHEET_NAME)
    except Exception:
        ws = ss.add_worksheet(title=_ESCAPE_SHEET_NAME, rows=3000, cols=10)
        ws.append_row(['시각', '날짜', '학번', '번호', '이름', '반',
                        '소요시간(초)', '힌트횟수', '페널티(초)', '최종시간(초)'])
        return ws


# 방탈출 탭 K열 이후 연구용 칸 (기존 A~J 10칸은 그대로 두어 순위·집계 로직에 영향 없음)
_ESCAPE_EXTRA_HEADER = ['세트ID', '출제방식', '문항1오답', '문항2오답', '문항3오답',
                        '고른오답(문항:보기)', '힌트본문항', '시각(KST)']
_ESCAPE_HEADER_OK = {'done': False}


def _escape_ensure_extra_header(ws):
    """방탈출 탭에 K~R 헤더가 없으면 추가 (프로세스당 1회)."""
    if _ESCAPE_HEADER_OK['done']:
        return
    need = 10 + len(_ESCAPE_EXTRA_HEADER)
    if ws.col_count < need:
        ws.add_cols(need - ws.col_count)
    head = ws.row_values(1)
    if len(head) < need:
        ws.update(range_name='K1', values=[_ESCAPE_EXTRA_HEADER])
    _ESCAPE_HEADER_OK['done'] = True


def _escape_log(row):
    """한 줄 기록 (백그라운드, 학생 응답 지연 없음)."""
    def job():
        try:
            ws = _escape_sheet()
            if len(row) > 10:
                try:
                    _escape_ensure_extra_header(ws)
                except Exception as e:
                    print(f"방탈출 헤더 확장 오류: {e}", flush=True)
            ws.append_row(row)
        except Exception as e:
            print(f"방탈출 시트 저장 오류: {e}")
    threading.Thread(target=job, daemon=True).start()


_ESCAPE_AWARD_MIN_DAYS = 10   # 이달의 시상 대상: 이번 달 이만큼 이상(날 수) 참여한 학생만
_ESCAPE_DAILY_LIMIT = 5       # 하루 도전 가능 횟수(순위에는 그날 가장 좋은 기록 하나만 반영)
_ESCAPE_MODE_BANK = '문제은행'
_ESCAPE_STARTS = defaultdict(int)   # (학번, 날짜) → 이 서버 프로세스에서 시작한 횟수(시트 기록 지연 대비)
_ESCAPE_STARTS_LOCK = threading.Lock()


def _escape_pick_bank(exclude_ids=(), n=3):
    """문제 은행에서 서로 다른 단원의 문제 n개를 무작위로 골라, 보기 순서도 섞어서 반환.
    exclude_ids(그날 이미 푼 문제)는 가능하면 빼고, 남은 문제가 모자라면 다시 쓴다."""
    import random
    from .escape_bank import BANK
    pool = [q for q in BANK if q['id'] not in set(exclude_ids)]
    if len({q['unit'] for q in pool}) < n:
        pool = list(BANK)
    units = random.sample(sorted({q['unit'] for q in pool}), n)
    picked = [random.choice([q for q in pool if q['unit'] == u]) for u in units]
    out = []
    for q in picked:
        order = list(range(4))
        random.shuffle(order)
        out.append({
            'id': q['id'], 'unit': q['unit'], 'topic': q['topic'], 'q': q['q'],
            'code': q.get('code', ''),
            'choices': [q['choices'][i] for i in order],
            'answer': order.index(q['answer']),
            'hint': q['hint'],
        })
    return out


def _escape_bank_set_id(questions):
    """방탈출 시트 K열(세트ID)에 남길 값: 'BANK:문항id,문항id,문항id'."""
    return 'BANK:' + ','.join(q.get('id', '') for q in questions)


def _escape_today_status(rows, student_id, today):
    """오늘 이 학생의 도전 횟수, 기록(최종시간) 목록, 오늘 이미 푼 문제 id."""
    mine = [r for r in (rows or []) if r['student_id'] == student_id and r['date'] == today]
    seen = set()
    for r in mine:
        sid = r.get('set_id', '')
        if sid.startswith('BANK:'):
            seen.update(x for x in sid[5:].split(',') if x)
    with _ESCAPE_STARTS_LOCK:
        started = _ESCAPE_STARTS[(student_id, today)]
    return max(len(mine), started), [r['final'] for r in mine], seen
_ESCAPE_CLASSES = ['1반', '2반', '3반', '4반', '5반']   # 매일방탈출 참여·집계 대상(정보 수업 반)
_KST_OFFSET = timedelta(hours=9)


def _kst_now():
    """한국 시각(naive). 서버(Render)는 UTC라서 datetime.now()를 그대로 쓰면 오전 9시 전
    (1교시 8:30 수업 등)의 기록이 전날 날짜로 잡힌다."""
    from datetime import timezone
    return datetime.now(timezone.utc).replace(tzinfo=None) + _KST_OFFSET


def _kst_today_str():
    return _kst_now().strftime('%Y-%m-%d')


def _escape_rows():
    """시트 전체 값(헤더 제외)을 dict 리스트로 반환. 실패 시 None.
    'date'는 시트 B열(예전 기록은 UTC 기준으로 적혀 있음) 대신 A열 시각(UTC)에
    9시간을 더한 한국 날짜로 계산한다. 그래야 오전 9시 전 기록도 그날로 집계된다."""
    for attempt in range(2):
        try:
            rows = _escape_sheet().get_all_values()[1:]
            out = []
            for r in rows:
                if len(r) < 10:
                    continue
                try:
                    stamp = None
                    try:
                        stamp = datetime.strptime(r[0].strip(), '%Y-%m-%d %H:%M:%S')
                    except ValueError:
                        pass
                    kst_date = (stamp + _KST_OFFSET).strftime('%Y-%m-%d') if stamp else r[1]
                    out.append({
                        'stamp': stamp, 'date': kst_date,
                        'student_id': r[2].strip(), 'student_num': r[3],
                        'student_name': r[4].strip(), 'class_name': r[5],
                        'duration': float(r[6]), 'hints': int(r[7]),
                        'penalty': float(r[8]), 'final': float(r[9]),
                        'set_id': r[10].strip() if len(r) > 10 else '',
                    })
                except ValueError:
                    continue
            return out
        except Exception as e:
            if attempt == 0:
                import time as _t
                _t.sleep(0.5)
                continue
            print(f"방탈출 시트 읽기 오류: {e}")
            return None


def _escape_validate(student_id, student_num, student_name):
    if not _re.fullmatch(r'\d{5}', student_id or ''):
        return '학번은 숫자 5자리로 입력해주세요. (예: 10113)'
    if student_id not in _VALID_IDS:
        return '학번을 다시 확인해주세요.'
    if not (student_num or '').isdigit() or int(student_id[3:5]) != int(student_num):
        return '학번 뒤 2자리와 번호가 일치하지 않습니다.'
    if len(str(student_name).strip()) < 2:
        return '이름을 정확히 입력해주세요.'
    return None


def escape_start(request):
    """학생용: 학번/번호/이름 입력 → 오늘 이미 참여했으면 결과 표시, 아니면 퀴즈 시작"""
    error = None
    if request.method == 'POST':
        student_id   = request.POST.get('student_id', '').strip()
        student_num  = request.POST.get('student_num', '').strip()
        student_name = request.POST.get('student_name', '').strip()
        error = _escape_validate(student_id, student_num, student_name)

        if not error and _class_from_student_id(student_id) not in _ESCAPE_CLASSES:
            error = '매일방탈출은 1~5반(정보 수업) 학생만 참여할 수 있어요. 학번을 다시 확인해주세요.'

        rows = None
        if not error:
            rows = _escape_rows()
            # 같은 학번으로 다른 이름의 기록이 이미 있으면 학번을 잘못 친 경우가 대부분이라 막는다.
            # (예: 다른 반 학생이 반 번호를 잘못 쳐서 남의 학번으로 기록되는 일)
            prev_names = {r['student_name'].replace(' ', '') for r in (rows or [])
                          if r['student_id'] == student_id}
            if prev_names and student_name.replace(' ', '') not in prev_names:
                error = (f'학번 {student_id}은(는) 다른 이름으로 참여한 기록이 있어요. '
                         '학번을 다시 확인해주세요. 내 학번이 맞다면 선생님께 알려주세요.')

        if not error:
            today = _kst_today_str()
            tries, finals, seen_ids = _escape_today_status(rows, student_id, today)
            if tries >= _ESCAPE_DAILY_LIMIT:
                return render(request, 'feedback/escape_result.html', {
                    'already': True, 'limit': _ESCAPE_DAILY_LIMIT, 'tries': tries,
                    'best': min(finals) if finals else None,
                    'student_name': student_name,
                })
            with _ESCAPE_STARTS_LOCK:
                _ESCAPE_STARTS[(student_id, today)] = tries + 1

            class_name = _class_from_student_id(student_id)
            request.session['escape_student'] = {
                'student_id': student_id, 'student_num': student_num,
                'student_name': student_name,
                'class_name': class_name,
            }
            # 문제 은행에서 서로 다른 단원 3문제를 무작위로(오늘 이미 푼 문제는 빼고), 보기 순서도 섞어서
            questions = _escape_pick_bank(exclude_ids=seen_ids)
            request.session['escape_questions'] = questions
            request.session['escape_set_id'] = _escape_bank_set_id(questions)
            request.session['escape_mode'] = _ESCAPE_MODE_BANK
            request.session['escape_try_no'] = tries + 1
            request.session['escape_prev_finals'] = finals
            request.session['escape_wrong_by_q'] = [0, 0, 0]
            request.session['escape_wrong_picks'] = []   # [[문항번호, 고른보기번호], ...] (1부터)
            request.session['escape_start_at'] = datetime.now().isoformat()
            request.session['escape_q'] = 0
            request.session['escape_hints'] = 0
            request.session['escape_hint_seen'] = []
            request.session['escape_wrong'] = 0
            return redirect('escape_play')

    return render(request, 'feedback/escape_start.html', {'error': error})


def escape_play(request):
    """학생용: 문제 1문제씩 출제, 힌트 요청, 정답 체크 → 3문제 완료 시 결과 저장"""
    student = request.session.get('escape_student')
    questions = request.session.get('escape_questions')
    if not student or not questions:
        return redirect('escape_start')

    qidx = request.session.get('escape_q', 0)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'hint':
            seen = request.session.get('escape_hint_seen', [])
            if qidx not in seen:
                seen.append(qidx)
                request.session['escape_hint_seen'] = seen
                request.session['escape_hints'] = request.session.get('escape_hints', 0) + 1
            return redirect('escape_play')

        if action == 'answer':
            try:
                choice = int(request.POST.get('choice', -1))
            except ValueError:
                choice = -1
            if choice == questions[qidx]['answer']:
                qidx += 1
                request.session['escape_q'] = qidx
                if qidx >= len(questions):
                    return _escape_finish(request)
                return redirect('escape_play')
            else:
                request.session['escape_wrong'] = request.session.get('escape_wrong', 0) + 1
                by_q = request.session.get('escape_wrong_by_q') or [0] * len(questions)
                while len(by_q) < len(questions):
                    by_q.append(0)
                by_q[qidx] += 1
                request.session['escape_wrong_by_q'] = by_q
                picks = request.session.get('escape_wrong_picks', [])
                picks.append([qidx + 1, choice + 1])
                request.session['escape_wrong_picks'] = picks
                return render(request, 'feedback/escape_play.html', {
                    'q': questions[qidx], 'qidx': qidx,
                    'total': len(questions),
                    'hint_seen': qidx in request.session.get('escape_hint_seen', []),
                    'wrong': True,
                })

    if qidx >= len(questions):
        return _escape_finish(request)

    return render(request, 'feedback/escape_play.html', {
        'q': questions[qidx], 'qidx': qidx,
        'total': len(questions),
        'hint_seen': qidx in request.session.get('escape_hint_seen', []),
        'wrong': False,
    })


def _escape_finish(request):
    """3문제 완료 처리: 소요시간·페널티 계산, 시트 저장, 결과 화면"""
    student = request.session.get('escape_student')
    start_at = request.session.get('escape_start_at')
    hints = request.session.get('escape_hints', 0)
    wrong = request.session.get('escape_wrong', 0)
    try:
        start_dt = datetime.fromisoformat(start_at)
    except Exception:
        start_dt = datetime.now()
    duration = max(0, (datetime.now() - start_dt).total_seconds())
    penalty = hints * _ESCAPE_HINT_PENALTY_SEC + wrong * _ESCAPE_WRONG_PENALTY_SEC
    final = duration + penalty
    today = _kst_today_str()

    result = {
        'date': today, 'student_id': student['student_id'],
        'student_num': student['student_num'], 'student_name': student['student_name'],
        'class_name': student['class_name'],
        'duration': round(duration, 1), 'hints': hints, 'wrong': wrong,
        'penalty': penalty, 'final': round(final, 1),
    }
    _escape_log([
        datetime.now().strftime('%Y-%m-%d %H:%M:%S'), today,
        student['student_id'], student['student_num'], student['student_name'],
        student['class_name'], result['duration'], hints, penalty, result['final'],
        # ── 연구용 칸 (K~R) ──
        request.session.get('escape_set_id', ''),
        request.session.get('escape_mode', ''),
        *((request.session.get('escape_wrong_by_q') or [0, 0, 0]) + [0, 0, 0])[:3],
        ', '.join(f"{q}:{c}" for q, c in request.session.get('escape_wrong_picks', [])),
        ', '.join(str(i + 1) for i in sorted(request.session.get('escape_hint_seen', []))),
        _kst_now().strftime('%Y-%m-%d %H:%M:%S'),
    ])

    try_no = request.session.get('escape_try_no', 1)
    prev = request.session.get('escape_prev_finals') or []
    best = min(prev + [result['final']])
    for k in ('escape_student', 'escape_questions', 'escape_start_at',
              'escape_q', 'escape_hints', 'escape_hint_seen', 'escape_wrong',
              'escape_set_id', 'escape_mode', 'escape_wrong_by_q', 'escape_wrong_picks',
              'escape_try_no', 'escape_prev_finals'):
        request.session.pop(k, None)

    return render(request, 'feedback/escape_result.html', {
        'already': False, 'result': result,
        'tries': try_no, 'limit': _ESCAPE_DAILY_LIMIT,
        'left': max(0, _ESCAPE_DAILY_LIMIT - try_no),
        'best': round(best, 1), 'is_best': result['final'] <= best,
    })


def _escape_dedupe_daily(rows):
    """학생별·날짜별(한국 날짜)로 그날 가장 좋은 기록(최종시간이 가장 짧은 것) 하나만 남김.
    하루 최대 _ESCAPE_DAILY_LIMIT번 도전할 수 있지만 순위·참여일에는 하루 한 기록만 반영한다."""
    best = {}
    for r in rows:
        k = (r['student_id'], r['date'])
        if k not in best or r['final'] < best[k]['final']:
            best[k] = r
    return sorted(best.values(), key=lambda x: (x['stamp'] or datetime.min))


def _escape_student_label(items):
    """한 학생의 기록들 중 가장 최근 기록의 이름·반을 대표로 씀(이름을 날마다 다르게 쳐도 한 사람으로 묶기 위함)."""
    last = max(items, key=lambda x: (x['stamp'] or datetime.min))
    return last['student_name'], last['class_name']


def _escape_rank(rows, key_fn, final_key='final'):
    """rows를 key_fn 기준으로 묶어 평균 final시간 오름차순 순위 리스트 반환."""
    groups = defaultdict(list)
    for r in rows:
        groups[key_fn(r)].append(r)
    out = []
    for key, items in groups.items():
        avg_final = sum(i[final_key] for i in items) / len(items)
        out.append({'key': key, 'avg_final': round(avg_final, 1), 'count': len(items), 'items': items})
    out.sort(key=lambda x: x['avg_final'])
    return out


def _escape_date(r):
    try:
        return datetime.strptime(r['date'], '%Y-%m-%d').date()
    except Exception:
        return None


def _escape_period_rows(rows, period, today=None):
    """period: 'weekly'(이번 주) | 'monthly'(이번 달) | 'semester'(전체 누적)"""
    today = today or _kst_now().date()
    if period == 'monthly':
        prefix = today.strftime('%Y-%m')
        return [r for r in rows if r['date'].startswith(prefix)]
    if period == 'semester':
        return list(rows)
    # weekly (기본값)
    week_start = today - timedelta(days=today.weekday())   # 이번주 월요일
    return [r for r in rows if (_escape_date(r) and _escape_date(r) >= week_start)]


def _escape_unpack_personal(ranked):
    """ranked: 학번(student_id)으로 묶은 _escape_rank 결과."""
    out = []
    for i, g in enumerate(ranked, start=1):
        sname, cname = _escape_student_label(g['items'])
        out.append({'rank': i, 'student_id': g['key'], 'student_name': sname,
                    'class_name': cname, 'avg_final': g['avg_final'], 'count': g['count']})
    return out


def _escape_unpack_class(ranked):
    out = []
    for i, g in enumerate(ranked, start=1):
        out.append({'rank': i, 'class_name': g['key'], 'avg_final': g['avg_final'], 'count': g['count']})
    return out


def _escape_award_list(groups, n=3):
    """시상 칸 목록: 기준(_ESCAPE_AWARD_MIN_DAYS일)을 채운 학생을 먼저, 자리가 남으면 아직
    도전 중인 학생으로 채운다(동기 부여용). groups는 평균 기록 순으로 정렬돼 있음."""
    elig = [g for g in groups if g['count'] >= _ESCAPE_AWARD_MIN_DAYS]
    rest = [g for g in groups if g['count'] < _ESCAPE_AWARD_MIN_DAYS]
    out = _escape_unpack_personal((elig + rest)[:n])
    for o in out:
        o['eligible'] = o['count'] >= _ESCAPE_AWARD_MIN_DAYS
        o['days_left'] = max(0, _ESCAPE_AWARD_MIN_DAYS - o['count'])
    return out


def _escape_find_rows(values, cls='', sid='', name=''):
    """방탈출 시트 전체 값에서 조건(반·학번·이름, 비어 있으면 무시)에 모두 맞는 행을 찾음.
    반환: [(시트 행 번호, 표시용 dict), ...]. 조건이 하나도 없으면 빈 목록(전체 삭제 방지)."""
    if not (cls or sid or name):
        return []
    name_n = name.replace(' ', '')
    out = []
    for i, r in enumerate(values[1:], start=2):
        if len(r) < 10:
            continue
        if cls and r[5].strip() != cls:
            continue
        if sid and r[2].strip() != sid:
            continue
        if name_n and r[4].replace(' ', '') != name_n:
            continue
        try:
            when = (datetime.strptime(r[0].strip(), '%Y-%m-%d %H:%M:%S') + _KST_OFFSET).strftime('%m/%d %H:%M')
        except ValueError:
            when = r[1]
        out.append((i, {'row': i, 'when': when, 'student_id': r[2], 'student_name': r[4],
                        'class_name': r[5], 'final': r[9]}))
    return out


def escape_cleanup(request):
    """교사용: 테스트·잘못된 방탈출 기록을 시트에서 삭제. 미리보기에서 본 조건 그대로 다시 찾아 지운다."""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')
    if request.method != 'POST':
        return redirect('escape_teacher')
    from urllib.parse import urlencode
    cls = request.POST.get('clean_class', '').strip()
    sid = request.POST.get('clean_id', '').strip()
    name = request.POST.get('clean_name', '').strip()
    try:
        ws = _escape_sheet()
        rows_idx = [i for i, _ in _escape_find_rows(ws.get_all_values(), cls, sid, name)]
        # 아래쪽 행부터, 붙어 있는 행은 한 번에 지운다(위부터 지우면 행 번호가 밀림)
        rows_idx.sort(reverse=True)
        k = 0
        while k < len(rows_idx):
            end = start = rows_idx[k]
            while k + 1 < len(rows_idx) and rows_idx[k + 1] == start - 1:
                k += 1
                start = rows_idx[k]
            ws.delete_rows(start, end)
            k += 1
        msg = f'✓ {len(rows_idx)}건을 삭제했습니다.' if rows_idx else '조건에 맞는 기록이 없어 지우지 않았습니다.'
    except Exception as e:
        print(f"방탈출 기록 삭제 오류: {e}", flush=True)
        msg = f'삭제 중 오류가 났습니다: {e}'
    return redirect('/escape/teacher/?' + urlencode({'clean_msg': msg}))


def escape_bank_view(request):
    """교사용: 문제 은행 전체 목록(단원별, 정답 표시)."""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')
    from .escape_bank import BANK, UNITS
    groups = [(u, [q for q in BANK if q['unit'] == u]) for u in UNITS]
    return render(request, 'feedback/escape_bank.html', {'groups': groups, 'total': len(BANK)})


_ESCAPE_PERIOD_LABELS = {'weekly': '이번 주', 'monthly': '이번 달', 'semester': '학기 전체(누적)'}


def escape_teacher(request):
    """교사용: 매일방탈출 기간별(주간/월간/학기) 순위 + 이달의 시상"""
    if not request.session.get('teacher_auth'):
        return redirect('teacher_dashboard')

    rows = _escape_dedupe_daily(_escape_rows() or [])
    rows = [r for r in rows if _class_from_student_id(r['student_id']) in _ESCAPE_CLASSES]
    today = _kst_now().date()

    # ── 기간 선택 (주간/월간/학기) ──
    period = request.GET.get('period', 'weekly')
    if period not in _ESCAPE_PERIOD_LABELS:
        period = 'weekly'
    period_rows = _escape_period_rows(rows, period, today)

    rank_class = request.GET.get('rank_class', '').strip()
    if rank_class not in _ESCAPE_CLASSES:
        rank_class = ''
    personal_rows = [r for r in period_rows
                     if not rank_class or _class_from_student_id(r['student_id']) == rank_class]
    personal_rank = _escape_rank(personal_rows, lambda r: r['student_id'])
    class_rank    = _escape_rank(period_rows, lambda r: r['class_name'])

    # ── 이달의 시상 (선택된 기간과 무관하게 항상 '이번 달' 기준) ──
    # 시상은 이번 달 _ESCAPE_AWARD_MIN_DAYS일 이상 참여한 학생만 (한 번만 하고 빨리 푼 학생이
    # 매일 참여한 학생보다 앞서는 것을 막기 위함). 참여 횟수 = 참여한 날 수(하루 1회만 인정).
    month_rows = _escape_period_rows(rows, 'monthly', today)
    month_ranked = _escape_rank(month_rows, lambda r: r['student_id'])
    grade_award = _escape_award_list(month_ranked)
    class_awards = {}
    for cls in _ESCAPE_CLASSES:
        cls_groups = [g for g in month_ranked if _class_from_student_id(g['key']) == cls]
        if not cls_groups:
            continue
        class_awards[cls] = {
            'top3': _escape_award_list(cls_groups),
            'eligible': sum(1 for g in cls_groups if g['count'] >= _ESCAPE_AWARD_MIN_DAYS),
            'participants': len(cls_groups),
        }

    # ── 기록 지우기(미리보기): 조건에 맞는 시트 기록을 보여 주고, 삭제는 escape_cleanup에서 ──
    clean = {k: request.GET.get(f'clean_{k}', '').strip() for k in ('class', 'id', 'name')}
    clean_matches = None
    if any(clean.values()):
        try:
            values = _escape_sheet().get_all_values()
            clean_matches = [m for _, m in _escape_find_rows(values, clean['class'], clean['id'], clean['name'])]
        except Exception as e:
            print(f"방탈출 기록 검색 오류: {e}", flush=True)
            clean_matches = []

    # 문제 은행 미리보기: 학생이 받는 것과 같은 방식으로 무작위 3문제
    from .escape_bank import BANK, UNITS
    bank_sample = _escape_pick_bank() if request.GET.get('sample') == '1' else None
    bank_units = [(u, sum(1 for q in BANK if q['unit'] == u)) for u in UNITS]

    return render(request, 'feedback/escape_teacher.html', {
        'hint_penalty': _ESCAPE_HINT_PENALTY_SEC,
        'wrong_penalty': _ESCAPE_WRONG_PENALTY_SEC,
        'all_classes': _ESCAPE_CLASSES,
        'clean_classes': CLASS_ORDER,
        'clean': clean,
        'clean_matches': clean_matches,
        'clean_msg': request.GET.get('clean_msg', ''),
        'daily_limit': _ESCAPE_DAILY_LIMIT,
        'bank_total': len(BANK),
        'bank_units': bank_units,
        'bank_sample': bank_sample,
        'rank_class': rank_class,
        'period': period,
        'period_label': _ESCAPE_PERIOD_LABELS[period],
        'period_options': [('weekly', '주간'), ('monthly', '월간'), ('semester', '학기')],
        'personal':   _escape_unpack_personal(personal_rank)[:(100 if rank_class else 30)],
        'class_rank': _escape_unpack_class(class_rank),
        'this_month': today.strftime('%Y년 %m월'),
        'award_min_days': _ESCAPE_AWARD_MIN_DAYS,
        'grade_award': grade_award,
        'class_awards': class_awards,
    })
