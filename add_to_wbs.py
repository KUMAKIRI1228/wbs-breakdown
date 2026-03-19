#!/usr/bin/env python3
"""
WBSスプレッドシートにプロジェクトとタスクを追加

引数でJSONファイルを受け取り、WBSに書き込む

セットアップ:
  1. pip install google-auth google-auth-oauthlib google-api-python-client
  2. Google Cloud Console で OAuth 2.0 クライアントIDを作成し、credentials.json を
     このスクリプトと同じフォルダに配置
  3. config.json にスプレッドシートIDを設定
  4. 初回実行時にブラウザ認証が開く → token.json が自動生成される
"""

import sys
import os
import json
import argparse
import pickle

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, 'config.json')
CREDENTIALS_PATH = os.path.join(SCRIPT_DIR, 'credentials.json')
TOKEN_PATH = os.path.join(SCRIPT_DIR, 'token.json')

SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

def load_config():
    """設定ファイルを読み込み"""
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_sheets_service():
    """Sheets APIサービスを取得（標準OAuth認証）"""
    creds = None

    # 既存のトークンがあれば読み込む
    if os.path.exists(TOKEN_PATH):
        with open(TOKEN_PATH, 'r', encoding='utf-8') as f:
            token_data = json.load(f)
        creds = Credentials.from_authorized_user_info(token_data, SCOPES)

    # トークンがない or 期限切れの場合
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                print(f"❌ {CREDENTIALS_PATH} が見つかりません")
                print("Google Cloud Console で OAuth 2.0 クライアントIDを作成し、")
                print("credentials.json をこのフォルダに配置してください。")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        # トークンを保存
        with open(TOKEN_PATH, 'w', encoding='utf-8') as f:
            f.write(creds.to_json())

    return build('sheets', 'v4', credentials=creds)

def get_wbs_data(service, config):
    """WBSの現在のデータを取得"""
    sheet_name = config['wbs_sheet_name']
    result = service.spreadsheets().values().get(
        spreadsheetId=config['spreadsheet_id'],
        range=f'{sheet_name}!A3:L1000'
    ).execute()
    return result.get('values', [])

def add_to_wbs(service, config, project_name, tasks, wbs_data):
    """WBSに追加"""
    spreadsheet_id = config['spreadsheet_id']
    sheet_name = config['wbs_sheet_name']

    print("📊 WBSに書き込み中...")

    # 最終行を取得
    last_row = len(wbs_data) + 3  # ヘッダー2行 + データ開始行3
    insert_row = last_row

    rows_to_add = []

    # プロジェクト行を追加
    project_row = ['', project_name, '', '', '', '', '', '', '', '', '', '']
    rows_to_add.append(project_row)

    # タスク行を追加
    for task in tasks:
        task_row = [
            '',  # No（数式で自動計算）
            '',  # Lv1（空）
            task['name'],  # Lv2
            task.get('status', '未着手'),
            task['assignee'],
            task['reviewer'],
            task.get('definition', ''),
            task.get('start_date', ''),
            task.get('end_date', ''),
            '',  # 実績開始日
            '',  # 実績完了日
            task.get('note', '')
        ]
        rows_to_add.append(task_row)

    # データを追加
    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=f'{sheet_name}!A{insert_row}:L{insert_row}',
        valueInputOption='USER_ENTERED',
        body={'values': rows_to_add}
    ).execute()

    print(f"✅ プロジェクト「{project_name}」を追加しました")
    print(f"✅ タスク {len(tasks)} 件を追加しました")

    # No列の数式を設定
    project_row_num = insert_row

    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=f'{sheet_name}!A{project_row_num}',
        valueInputOption='USER_ENTERED',
        body={'values': [['']]}
    ).execute()

    for i in range(len(tasks)):
        task_row_num = project_row_num + 1 + i
        formula = f'=IF(B{task_row_num}<>"","",COUNTA($C$3:C{task_row_num}))'
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!A{task_row_num}',
            valueInputOption='USER_ENTERED',
            body={'values': [[formula]]}
        ).execute()

    print("\n✨ 完了!")

def main():
    parser = argparse.ArgumentParser(description='WBSにプロジェクトとタスクを追加')
    parser.add_argument('json_file', help='プロジェクトとタスクのJSONファイル')
    args = parser.parse_args()

    # 設定読み込み
    config = load_config()

    # JSONファイルを読み込み
    with open(args.json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    project_name = data['project_name']
    tasks = data['tasks']

    # 確認表示
    print("=" * 80)
    print("📋 以下の内容でWBSに追加します")
    print("=" * 80)
    print(f"\nプロジェクト: {project_name}")
    print(f"タスク数: {len(tasks)}")

    for i, task in enumerate(tasks, 1):
        print(f"\n{i}. {task['name']}")
        print(f"   担当: {task['assignee']} / 確認: {task['reviewer']}")
        if task.get('definition'):
            print(f"   完了の定義: {task['definition']}")
        if task.get('start_date') and task.get('end_date'):
            print(f"   期間: {task['start_date']} 〜 {task['end_date']}")

    print("\n" + "=" * 80)

    # サービス取得
    service = get_sheets_service()
    wbs_data = get_wbs_data(service, config)

    # WBSに追加
    add_to_wbs(service, config, project_name, tasks, wbs_data)

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n❌ エラー: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
