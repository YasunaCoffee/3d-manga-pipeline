# Blender MCP セットアップ（2026-12-02）

## 環境
- Mac（Apple M1 Pro、Metal）。Blender 3.6.4（`/Applications/Blender.app`）。UIは日本語。
- RTX 4080 は別マシン。ここでのテスト描画は Eevee で行った。
- `uv` / `uvx` は `~/.local/bin`。

## 手順
1. **MCPサーバー**：プロジェクトの [`.mcp.json`](../.mcp.json) に `blender` を追加した。グローバル設定は変えていない。
   - コマンドは `uvx mcp-for-blender`。`uvx` は `spawn uvx ENOENT` を避けるためフルパスで書いた。
   - `BLENDER_HOST=localhost`、`BLENDER_PORT=9876`、`DISABLE_TELEMETRY=true`。
2. **アドオン**：`uvx mcp-for-blender install-addon` を実行した。
   - `~/Library/Application Support/Blender/3.6/scripts/addons/blender_mcp.py` に入る。
   - `uvx mcp-for-blender addon-paths` で、入る場所を先に確認できる。
3. **Blender側**：Preferences → Add-ons で「MCP for Blender」を有効にする。3Dビューで N キーを押し、「MCP for Blender」タブで「Start MCP Server」を押す。
4. **Claude Code側**：`.mcp.json` のサーバーは最初に一度承認が必要。承認したら、セッションを再起動する。
   - 状態は `claude mcp list` で確認する。`⏸ Pending approval` なら、まだ承認されていない。
5. **テスト**：[`scripts/test_scene.py`](../scripts/test_scene.py) を実行する。
   - 立方体を消し、アーマチュア付きのローポリ人型を作る。右手を上げて振るポーズにし、カメラを置いて `renders/test_pose.png`（1024×1024）を書き出す。
   - MCP の `execute_blender_code` で流すか、ソケットに直接送る：`python3 scripts/bl_send.py scripts/test_scene.py`。

## 確認したこと
- MCPサーバー（`uvx mcp-for-blender`）を stdio で直接起動し、ツールを呼んで確かめた。
- `tools/list` を呼ぶと、12個のツールが返った。
- `get_scene_info` でシーンを読めた。
- `execute_blender_code` で `test_scene.py` を流し、シーンを作り直して `renders/test_pose.png` を描画できた。

## ハマったこと
- **リポジトリ名とパッケージ名が変わっていた**：`ahujasid/blender-mcp` は今は `ahujasid/mcp-for-blender`。PyPI のパッケージも `mcp-for-blender`（旧名の `blender-mcp` もまだ動く）。
- **サイドバーのボタン名**：README に「Start MCP Server」と「Connect to Claude」の両方の表記がある。
- **デスクトップアプリでは承認画面が出なかった**：`.mcp.json` のサーバーが承認待ちのまま残った。ターミナルで `claude` を起動して承認する必要がある。
- **承認前から開いていたセッションには、ツールが出てこない**：承認後に `claude mcp list` が `✔ Connected` になっても、そのセッションには `mcp__blender__*` のツールが現れなかった。新しいセッションを開き直す必要がある。
- **日本語UIではノード名が翻訳される**：`nodes["Principled BSDF"]` が KeyError になる（「プリンシプルBSDF」になっている）。ノードは `n.type == "BSDF_PRINCIPLED"` のように型で探す。
- **ポーズはアーマチュア空間の軸で回す**：横向きのボーン（腕）は、ローカル軸で `rotation_euler` を入れると、思った向きに回らなかった（腕が前に突き出た）。`pose_bone.matrix` に、ボーンの根元を中心にしたワールド軸の回転を掛けると、意図どおりになった（親→子の順に適用）。
- **`renders/` は `.gitignore` 対象**：描画結果はコミットされない。

## 安全面
- アドオンのソケットには認証がない。localhost 以外には公開しない。
- `execute_blender_code` は任意の Python を実行できる。作業中の .blend は先に保存しておく。
