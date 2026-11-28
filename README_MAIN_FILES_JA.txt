ObungBot メインファイル追加セット

このZIPには、現在のリポジトリに不足しているメインファイルだけを入れています。
既存の cogs/ と utils/ は置き換えません。

含まれるファイル:
- main.py
- config.py
- database.py
- requirements.txt

導入手順:
1. ZIPを展開する。
2. 4つのファイルをGitHubリポジトリの一番上（cogs/ や utils/ と同じ階層）に追加する。
3. GitHubへCommitする。
4. FadeHostのRuntimeをPython 3.13にする。
5. Build commandは空欄、Start commandは python main.py にする。
6. FadeHostのEnvironment variablesに DISCORD_TOKEN を設定する。
7. Deployする。

注意:
- Discord Bot TokenをGitHubに書かないでください。
- Application IDは初期値として以前の値を設定しています。
- GUILD_IDは任意です。設定すると指定サーバー向けにスラッシュコマンドを同期します。
- このセットは現在の cogs/control_panel.py を読み込む最小構成です。
- 既存の設定パネル側ファイルが別のDBパスを使っている場合は、utils/settings_manager.py のDB_PATH設定も確認してください。
