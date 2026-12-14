#!/usr/bin/env python3
"""対象版の識別値の一覧を作り、記録した一覧と現在の状態を照合する。

使い方:
  revision_manifest.py manifest <dir>                  ファイルごとの SHA-256 を JSON で出す
  revision_manifest.py save <dir> <record.json>         一覧を記録ファイルに保存する
  revision_manifest.py compare <dir> <record.json>      記録と現在の状態を照合する

compare は、追加・削除・変更されたファイルを列挙し、
一致すれば exit 0、差があれば exit 1、記録が読めなければ exit 2 を返す。
.git の中身は対象にしない。シンボリックリンクがあれば場所を示して exit 2 で止める。
"""
import hashlib
import json
import os
import sys


def iter_files(root, exclude=None):
    def onerror(err):
        raise err

    if os.path.islink(root):
        raise OSError(f"シンボリックリンクを照合できません: {root}")
    for dirpath, dirnames, filenames in os.walk(root, onerror=onerror):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in dirnames + filenames:
            path = os.path.join(dirpath, name)
            if os.path.islink(path):
                raise OSError(f"シンボリックリンクを照合できません: {path}")
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            if exclude is not None and os.path.realpath(path) == exclude:
                continue
            yield os.path.relpath(path, root), path


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(root, exclude=None):
    return {rel: sha256_of(path) for rel, path in iter_files(root, exclude)}


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    root = sys.argv[2]
    if not os.path.isdir(root):
        print(f"対象フォルダがありません: {root}")
        return 2
    if cmd == "manifest":
        try:
            manifest = build_manifest(root)
        except OSError as e:
            print(f"対象を読めません: {e}")
            return 2
        print(json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True))
        return 0
    if cmd == "save" and len(sys.argv) == 4:
        record = os.path.realpath(sys.argv[3])
        try:
            manifest = build_manifest(root, exclude=record)
        except OSError as e:
            print(f"対象を読めません: {e}")
            return 2
        with open(record, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False, sort_keys=True)
        print(f"識別値の一覧を保存しました: {sys.argv[3]}")
        return 0
    if cmd == "compare" and len(sys.argv) == 4:
        record = os.path.realpath(sys.argv[3])
        try:
            with open(record, encoding="utf-8") as f:
                expected = json.load(f)
        except Exception as e:
            print(f"記録を読めません: {e}")
            return 2
        if not isinstance(expected, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in expected.items()
        ):
            print("記録の形式が違います: ファイル名と識別値の対応表ではありません")
            return 2
        try:
            current = build_manifest(root, exclude=record)
        except OSError as e:
            print(f"対象を読めません: {e}")
            return 2
        diffs = []
        for key in sorted(set(expected) | set(current)):
            if key not in expected:
                diffs.append(f"追加: {key}")
            elif key not in current:
                diffs.append(f"削除: {key}")
            elif expected[key] != current[key]:
                diffs.append(f"変更: {key}")
        if not diffs:
            print("記録と現在の状態は一致しています")
            return 0
        print("\n".join(diffs))
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
