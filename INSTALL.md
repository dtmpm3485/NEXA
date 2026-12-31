# NEXA インストール

## 自動インストール

Linux / macOS / Termux（Android）:

```sh
curl -fsSL https://raw.githubusercontent.com/dtmpm3485/NEXA/main/install.sh | sh
```

Windows（PowerShell）:

```powershell
irm https://raw.githubusercontent.com/dtmpm3485/NEXA/main/install.ps1 | iex
```

インストーラは OS / CPU を判別して、GitHub Release の最新版から
`nexa-<platform>.zip`（linux-x64 / linux-arm64 / macos-arm64 / macos-x64 /
windows-x64 / android / android-armv7a）をダウンロードし、
`~/.nexa/NEXA` へ配置します。配布元は環境変数で差し替えられます:

- `NEXA_BASE_URL`: zip の置き場所（既定 `https://github.com/dtmpm3485/NEXA/releases/latest/download`）。
  例: `NEXA_BASE_URL=https://github.com/dtmpm3485/NEXA/releases/download/v1.0.0-rc.1`
- `NEXA_REPO`: GitHub リポジトリ（既定 `dtmpm3485/NEXA`）
- `NEXA_HOME`: 配置先の親ディレクトリ（既定 `~/.nexa`）

手動で入れる場合は Release から自分のプラットフォームの zip を落として
展開し、中の `NEXA/nexa`（Windows は `nexa.exe`）を実行してください。
Python 3 が必要です（パッケージ実行用ホスト）。

---

## 配布する側の手順（メンテナ向け）

### A. 手動で Release へ上げる

1. 全プラットフォームのバイナリをリポジトリ直下に揃える
   （`nexa`, `nexa-linux-arm64`, `nexa-macos-arm64`, `nexa-macos-x64`,
   `nexa.exe`, `nexa-android-aarch64`, `nexa-android-armv7a`。
   ビルド手順は `ports/BUILD.md`）。
2. zip を作る:

   ```sh
   python3 tools/package_release.py   # dist/nexa-<platform>.zip ×7 + SHA256SUMS.txt
   ```

3. GitHub で `dtmpm3485/NEXA` → **Releases** → **Draft a new release**。
   - Tag: `v1.0.0-rc.1`（バイナリの `--version` と合わせる。新規作成でよい）
   - Title: `NEXA 1.0.0-rc.1`
   - **「Set as a pre-release」は付けない**。インストーラは
     `releases/latest/download` を見るため、pre-release だと最新版として
     拾われずダウンロードに失敗する。
   - `dist/` の zip 7 個と `SHA256SUMS.txt` を添付して **Publish release**。
4. 確認: 別環境で上の自動インストールコマンドを実行し、`nexa --version` が出ること。

コマンドラインから上げる場合（`gh` ログイン済み）:

```sh
gh release create v1.0.0-rc.1 --title "NEXA 1.0.0-rc.1" --notes "自動ビルド" \
  dist/nexa-*.zip dist/SHA256SUMS.txt
# 既にある Release へ差し替える場合:
gh release upload v1.0.0-rc.1 dist/nexa-*.zip dist/SHA256SUMS.txt --clobber
```

### B. Actions で自動化する（ワークフローの手動追加）

ワークフロー定義は `docs/release.yml` にある。`.github/workflows/` への
追加は GitHub 画面から手動で行う:

1. GitHub で `dtmpm3485/NEXA` → **Actions** タブ → **New workflow** →
   **set up a workflow yourself**。
2. ファイル名を `release.yml` にし、中身を `docs/release.yml` の内容で
   置き換えて **Commit changes**。
   （既に `.github/workflows/release.yml` がある場合はそのファイルを開き、
   鉛筆アイコンで中身を `docs/release.yml` に差し替える。）
3. 以後は `v*` タグを push するか、Actions 画面で **release** →
   **Run workflow**（タグ名を入力）すると、全プラットフォームのビルド →
   `tools/package_release.py` → Release へのアップロードまで自動で走る。
   同じタグの Release が既にあれば `--clobber` で差し替わる。
