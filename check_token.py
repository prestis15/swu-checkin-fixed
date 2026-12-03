# -*- coding: utf-8 -*-
"""只验证 token 是否有效，不打卡。

用法：
    python check_token.py                # 读 SWU_TOKEN 或 .token_cache
    python check_token.py 你的token
退出码：0 有效 / 4 网络错误 / 6 token 失效 / 7 接口异常
"""
import os
import sys
import time

import requests

from get_info import (
    ApiError,
    TokenExpired,
    get_dormitory,
    get_student_id,
    get_transition_today,
)

NET_ERRORS = (requests.exceptions.Timeout, requests.exceptions.ConnectionError)


def _read_token():
    token = os.getenv('SWU_TOKEN', '').strip()
    if token:
        return token
    if len(sys.argv) > 1:
        return sys.argv[1].strip()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.token_cache')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except OSError:
        return ''


def main():
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    token = _read_token()
    if not token:
        print('缺少 token：请先运行 get_token.bat，或设置 SWU_TOKEN。')
        print("  PowerShell: $env:SWU_TOKEN = \"你的token\"")
        return 1

    print('token 长度:', len(token))
    try:
        student_id = get_student_id(token)
        print('✅ token 有效，学号:', student_id)

        dorm = get_dormitory(token)['data']['columnList']
        by_prop = {}
        lat = lng = None
        for col in dorm:
            if not isinstance(col, dict):
                continue
            if col.get('prop'):
                by_prop[col['prop']] = col.get('value')
            if lat is None and col.get('latitude') is not None:
                lat, lng = col.get('latitude'), col.get('longitude')
        print('   宿舍地址:', by_prop.get('qsqddd') or '(接口未返回)')
        print('   签到范围:', by_prop.get('qdbj') or '(接口未返回)')
        print('   接口坐标:', (lat, lng) if lat is not None else '(接口未返回，用默认坐标)')

        task = get_transition_today(token)
        now = time.strftime('%Y-%m-%d %H:%M:%S')
        print('   当前时间:', now)
        if task is None:
            print('   今日任务: 暂无（可能未到 21:00，或今天不用打卡）')
        else:
            print('   今日任务:', task.get('id'))
            print('   签到状态:', task.get('qdzt'))
        return 0
    except TokenExpired:
        print('❌ token 已失效，请重新运行 get_token.bat 扫码获取。')
        return 6
    except NET_ERRORS as exc:
        print('❌ 网络错误：%s' % type(exc).__name__)
        return 4
    except ApiError as exc:
        print('❌ 接口异常：%s' % exc)
        return 7
    except (KeyError, TypeError, IndexError) as exc:
        print('❌ 接口返回结构异常：%s: %s' % (type(exc).__name__, exc))
        return 7


if __name__ == '__main__':
    sys.exit(main())
