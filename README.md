# WBS Breakdown Tool（共有版）

WBSスプレッドシートにプロジェクトとタスクを追加するツール。

## セットアップ

### 1. 依存パッケージのインストール

```bash
pip install google-auth google-auth-oauthlib google-api-python-client
```

### 2. Google Cloud Console で認証情報を取得

1. [Google Cloud Console](https://console.cloud.google.com/) にアクセス
2. プロジェクトを選択（または新規作成）
3. 「APIとサービス」→「認証情報」を開く
4. 「認証情報を作成」→「OAuth クライアント ID」を選択
5. アプリケーションの種類: 「デスクトップアプリ」
6. 作成後、JSONをダウンロード
7. ファイル名を `credentials.json` に変更し、このフォルダに配置

### 3. Google Sheets API を有効化

1. Google Cloud Console の「APIとサービス」→「ライブラリ」
2. 「Google Sheets API」を検索して有効化

### 4. config.json の設定

`config.json` にスプレッドシートIDを設定（デフォルトで設定済み）:

```json
{
  "spreadsheet_id": "スプレッドシートのID",
  "wbs_sheet_name": "シート1",
  "member_sheet_name": "メンバー"
}
```

スプレッドシートIDはURLの `/d/` と `/edit` の間の文字列です。

### 5. 初回実行

初回実行時にブラウザが開き、Googleアカウントでの認証を求められます。
認証後、`token.json` が自動生成されます（2回目以降は自動ログイン）。

## 使い方

```bash
python3 add_to_wbs.py /path/to/data.json
```

### 入力JSONのフォーマット

```json
{
  "project_name": "プロジェクト名",
  "tasks": [
    {
      "name": "タスク名",
      "assignee": "担当者",
      "reviewer": "確認者",
      "status": "未着手",
      "definition": "完了の定義",
      "start_date": "2026/03/19",
      "end_date": "2026/03/20",
      "note": ""
    }
  ]
}
```

## ファイル構成

```
shareable/
├── README.md           ← このファイル
├── add_to_wbs.py       ← メインスクリプト
├── config.json         ← 設定ファイル（スプレッドシートIDなど）
├── credentials.json    ← Google OAuth認証情報（各自で配置、git管理外）
└── token.json          ← 認証トークン（初回実行時に自動生成、git管理外）
```

## 注意

- `credentials.json` と `token.json` は **絶対にgitにコミットしない** こと
- スプレッドシートへの編集権限が必要です
