ObungBot 詳細設定システム - 導入手順
======================================

内容
----
cogs/control_panel.py
    Discord上の設定パネル。既存の /settings と衝突しないよう
    /settings-panel というコマンド名にしています。

utils/settings_manager.py
    SQLiteへのサーバー別設定保存、自動保存、変更履歴。

utils/permissions.py
    各コマンドに組み込む権限チェック関数。

導入方法
--------
1. ZIPを展開します。
2. cogs と utils の中身を、ObungBotの同名フォルダに追加します。
   既存ファイルは上書きしないでください。
3. requirements.txt に discord.py がなければ追加してください。
   discord.py>=2.4,<3.0
4. main.py の extension 読み込み処理に、次を追加します。

   await self.load_extension("cogs.control_panel")

   ※既存の load_extension の書き方に合わせてください。
   ※setup_hook内で読み込む構成を想定しています。
5. Botを再起動し、Discordで /settings-panel を実行します。

データベース
------------
既存の obungbot.db に専用テーブルを追加します。
既存テーブルは削除・変更しません。
DB_PATH は utils/settings_manager.py で指定できます。
Botの起動ディレクトリとDBの場所が違う場合は、既存DBのパスに合わせてください。

既存コマンドとの連携
--------------------
権限を設定したいコマンドの処理冒頭で、次のように呼び出します。

from utils.permissions import configured_command_check

if not await configured_command_check(interaction, "point_show"):
    return

例:
- point_show
- leaderboard

設定画面に表示される設定だけでは、既存コマンドの動作は自動では変わりません。
必ず対象コマンド側にチェック処理を追加してください。

安全上の注意
------------
- このパネル自体はサーバー管理者だけが操作できます。
- Botオーナー専用・管理者専用の危険な操作は、
  設定で一般参加者に開放できないようにしてください。
- /settings-panel は既存の /settings と重複しない名前です。
- この版のパネル操作は15分で期限切れになります。
  期限切れ後は /settings-panel を再実行してください。
- 設定変更は操作時点でSQLiteに自動保存されます。

注意
----
この追加ファイルは既存プロジェクト全体を置き換えるものではありません。
現在のmain.py、database.py、各Cogの内容に合わせた統合確認が必要です。
