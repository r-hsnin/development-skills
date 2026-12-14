#!/usr/bin/env python3
"""ファイルの移行計画、コピー、参照先を読み取りだけで検査する。

使い方  python3 scripts/check_migration.py before|copy|links map.json root
環境    Python 3.10 以降の標準ライブラリ、対象を読み取る権限
終了番号  0 は合格または参照の対象外、1 は不一致、2 は入力の誤りや未確認
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import lzma
from urllib.parse import unquote
import zipfile
import zlib


class Unknown(ValueError):
    """確認できなかった理由だけを表示し、入力した本文は表示しない。"""


def require(ok, reason):
    if not ok:
        raise Unknown(reason)


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), '一覧の項目名が重複')
    return dict(pairs)


def string(value):
    return isinstance(value, str) and value.strip() and '\0' not in value


def relative(name):
    require(string(name) and '\\' not in name and not re.match(r'^[A-Za-z]:', name)
            and not {'', '.', '..'}.intersection(name.split('/')),
            '範囲外または不正な相対パス')
    return name


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(131072), b''):
        h.update(chunk)
    return h.hexdigest()


def office(stream):
    members = {}
    with zipfile.ZipFile(stream) as archive:
        for info in archive.infolist():
            name = relative(info.filename.removesuffix('/'))
            if info.is_dir():
                continue
            require(name not in members, '文書内で名前が重複')
            with archive.open(info) as part:
                members[name] = digest(part)
    require(members, '文書内のファイルが0件')
    return members


def stamp(path):
    try:
        s = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    return s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def kind(s):
    if not s:
        return 'missing'
    for test, name in [(stat.S_ISLNK, 'symlink'), (stat.S_ISDIR, 'tree'),
                       (stat.S_ISREG, 'file')]:
        if test(s[2]):
            return name
    raise Unknown('通常のファイル、フォルダー、シンボリックリンク以外は未確認')


class Inspection:
    def __init__(self, root, stage):
        self.root = root
        self.stage = stage
        self.results = []
        self.seen = {}
        self.location = None

    def add(self, item, path, passed, reason, **values):
        self.results.append(dict(type=item, path=path, passed=passed, evidence=reason, **values))

    def observe(self, path):
        current = stamp(path)
        require(self.seen.setdefault(path, current) == current, '読み取り中に更新された')
        return kind(current)

    def verify(self):
        for path, first in self.seen.items():
            try:
                if stamp(path) == first:
                    continue
            except OSError:
                pass
            name = str(path.relative_to(self.root)) if path.is_relative_to(self.root) else 'map.json'
            self.add('changed', name, None, '読み取り中に更新されたか、再確認できない')

    def inspect(self, name):
        """移行表のパスでは途中のシンボリックリンクをたどらない。"""
        self.location = name
        path = self.root
        for part in relative(name).split('/'):
            path /= part
            found = self.observe(path)
            if path != self.root / name:
                require(found != 'symlink', '途中にリンクがあり範囲を確認できない')
                if found != 'tree':
                    return 'missing'
        return found

    def resolve(self, parent, target, via=None):
        """相対参照を一段ずつ調べ、途中でも対象の外に出ないようにする。"""
        path = self.root / parent
        pending = []
        hops = 0
        while True:
            require(string(target) and '\\' not in target and not target.startswith('/')
                    and not re.match(r'^[a-zA-Z][\w+.-]*:', target), '範囲外または相対参照ではない')
            pending.extend(reversed(target.split('/')))
            while pending:
                part = pending.pop()
                if part in ('', '.'):
                    continue
                if part == '..':
                    require(path != self.root, '参照先が範囲外')
                    path = path.parent
                    continue
                path /= part
                entry = self.observe(path)
                if via is not None:
                    via.add(str(path.relative_to(self.root)))
                if entry == 'symlink':
                    hops += 1
                    require(hops <= 40, 'リンクが循環しているか長すぎる')
                    target = os.readlink(path)
                    path = path.parent
                    break
                if pending and entry != 'tree':
                    require('..' not in pending, '途中のフォルダーを確認できない')
                    return str(path.joinpath(*reversed(pending)).relative_to(self.root)), False
            else:
                return str(path.relative_to(self.root)), self.observe(path) != 'missing'

    def walk(self, folder):
        for path in sorted((self.root / folder).iterdir()):
            name = str(path.relative_to(self.root))
            self.location = name
            entry = self.observe(path)
            require(entry != 'missing', '一覧の読み取り中に更新された')
            yield name, entry
            if entry == 'tree':
                yield from self.walk(name)

    def load(self, path):
        require(self.observe(path) == 'file', '移行表を読めない')
        plan = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)
        require(isinstance(plan, dict), '移行表の形式が違う')
        if 'approved' in plan:
            require(isinstance(plan['approved'], dict), '承認した一覧の形式が違う')
        self.approved = plan.pop('approved', None)
        self.plan = plan
        self.destination = relative(plan['destination'])
        self.sensitive = plan['case_sensitive']
        require(self.sensitive is None or type(self.sensitive) is bool, '大文字と小文字の設定が不正')
        require(isinstance(plan['files'], list) and plan['files'], '移行対象が0件または形式が違う')
        require(isinstance(plan['references'], list), '参照元の形式が違う')
        for item in plan['files']:
            old, new = relative(item['old']), relative(item['new'])
            self.location = old
            require(string(item['purpose']), '用途がない')
            method = item['method']
            require(method in ('tree', 'sha256', 'office', 'symlink'), '比較方法が不明')
            dest = PurePosixPath(self.destination)
            require(PurePosixPath(new).is_relative_to(dest) and (new != self.destination or method == 'tree')
                    and not PurePosixPath(old).is_relative_to(dest)
                    and not dest.is_relative_to(old), '移行先の範囲外または移行元と重なる')
            if method == 'symlink':
                require(string(item.get('target')), '未指定のリンク先')
        packed = json.dumps(plan, sort_keys=True).encode()
        self.plan_hash = hashlib.sha256(packed).hexdigest()
        self.location = 'map.json'
        if self.approved is None:
            require(self.stage == 'before', '承認した一覧がない')
        else:
            require(isinstance(self.approved, dict) and isinstance(self.approved.get('files'), list)
                    and self.approved['files'], '承認した一覧が空または形式が違う')
            require(re.fullmatch('[a-f0-9]{64}', self.approved['plan_sha256']), '承認時の計画の識別値が不正')
            if self.approved['plan_sha256'] != self.plan_hash:
                self.add('plan', 'map.json', False, '承認後に計画が変わった。再提示が必要')
            approved = self.approved['files']
            for key in ('old', 'new'):
                require(len({row[key] for row in approved}) == len(approved), '承認した一覧の名前が重複')
            for row in approved:
                relative(row['old'])
                relative(row['new'])
                require(row['method'] in ('sha256', 'office', 'symlink'), '承認した比較方法が不正')
                if row['method'] == 'symlink':
                    require(string(row['link']) and string(row['target']), '承認したリンク先が不正')
                if row['method'] == 'office':
                    require(isinstance(row['members'], dict) and row['members']
                            and all(relative(k) and re.fullmatch('[a-f0-9]{64}', v)
                                    for k, v in row['members'].items()), '承認した文書の一覧が不正')
                require(re.fullmatch('[a-f0-9]{64}', row['sha256']), '承認時の識別値が不正')

    def expand(self):
        rows = []
        for item in self.plan['files']:
            old, new, method = item['old'], item['new'], item['method']
            entry = self.inspect(old)
            if entry == 'missing':
                self.add('source', old, False if self.approved else None, '移行元がない', old=old, new=new)
                continue
            if method != 'tree':
                rows.append(dict(old=old, new=new, method=method))
                if method == 'symlink':
                    rows[-1]['target'] = item['target']
                continue
            if entry != 'tree':
                self.add('source', old, False, '指定したフォルダーではない', old=old, new=new)
                continue
            for name, found in self.walk(old):
                if found == 'tree':
                    continue
                row = dict(old=name, new=new + name[len(old):], method='sha256')
                if found == 'symlink':
                    row.update(method='symlink', target=os.readlink(self.root / name))
                rows.append(row)
        require(rows or self.approved, '対象のファイルが0件')
        return rows

    def collisions(self, rows):
        """同じ親を共有する予定はまとめ、ファイルと親の重複は残す。"""
        index = {}
        sensitive = self.sensitive is True

        def compare(name, directory, owner, existing=False):
            matches = index.setdefault(name.casefold(), {})
            for (other, folder), prior in matches.items():
                if directory and folder and other == name:
                    continue
                warn = sensitive and name != other
                tag = '注意' if warn else '衝突'
                who = '既存' if existing else '予定'
                self.add('collision', other, warn, f'{tag}。予定の {other} と{who}の {name}',
                         old=prior['old'], new=prior['new'], other=name,
                         other_old=None if existing else owner['old'])
            if not existing:
                matches[name, directory] = owner

        for row in rows:
            parts = row['new'].split('/')
            for depth in range(1, len(parts)+1):
                compare('/'.join(parts[:depth]), depth < len(parts), row)
        path = self.root
        for part in self.destination.split('/'):
            self.observe(path)
            for sibling in sorted(path.iterdir()):
                if sibling.name.casefold() == part.casefold() and sibling.name != part:
                    compare(str(sibling.relative_to(self.root)), False, None, True)
            path /= part
            found = self.observe(path)
            require(found != 'symlink', '移行先の範囲を確認できない')
            if found != 'tree':
                if found != 'missing':
                    compare(str(path.relative_to(self.root)), False, None, True)
                else:
                    self.add('empty', self.destination, None, '専用フォルダーがない')
                return
        for name, found in self.walk(self.destination):
            compare(name, False, None, True)
            self.add('empty', name, False, '専用フォルダーが空ではない')

    def read(self, row, side):
        name = row[side]
        filename = self.root / name
        method = row['method']
        found = self.inspect(name)
        if found != ('symlink' if method == 'symlink' else 'file'):
            self.add('kind', name, False, f'{method} として比較できない。実際は {found}',
                     old=row['old'], new=row['new'])
            return None
        if found == 'symlink':
            target = os.readlink(filename)
            self.resolve(Path(name).parent, target)
            return dict(sha256=hashlib.sha256(os.fsencode(target)).hexdigest(), link=target)
        with filename.open('rb') as stream:
            actual = dict(sha256=digest(stream))
            if method == 'office':
                stream.seek(0)
                actual['members'] = office(stream)
            return actual

    def compare_file(self, row, side, actual):
        name = row[side]
        expected = row
        if side == 'new' and row['method'] == 'symlink':
            expected = dict(link=row['target'])
        if row['method'] == 'office':
            expected, actual = row['members'], actual['members']
            require(isinstance(expected, dict) and expected, '承認した文書内の一覧が不正')
        else:
            key = 'link' if row['method'] == 'symlink' else 'sha256'
            expected, actual = {key: expected[key]}, {key: actual[key]}
        for key in sorted(expected.keys() | actual.keys()):
            before, now = expected.get(key), actual.get(key)
            if before != now:
                self.add('content', name, False,
                         f'{key} が異なる。承認時の予定 {before}、実際 {now}',
                         old=row['old'], new=row['new'])

    def compare_names(self, rows, side):
        expected = {r[side]: r for r in self.approved['files']}
        if side == 'old':
            actual = {r['old']: r for r in rows}
        else:
            dest = self.inspect(self.destination)
            require(dest != 'symlink', '移行先の範囲を確認できない')
            if dest == 'tree':
                actual = {name: {} for name, entry in self.walk(self.destination) if entry != 'tree'}
            else:
                self.add('destination', self.destination, False, '移行先のフォルダーがない')
                actual = {}
        delta = len(actual) - len(expected)
        self.add('count', side, delta == 0, f'件数は承認時 {len(expected)}、現在 {len(actual)}、差 {delta:+d}')
        for name in sorted(expected.keys() ^ actual.keys()):
            row = expected.get(name, actual.get(name))
            self.add('name', name, False, '不足' if name in expected else '予定外の名前',
                     old=row.get('old'), new=row.get('new', name))
        for name in sorted(expected.keys() & actual.keys()):
            row = expected[name]
            if side == 'old' and any(actual[name][k] != row.get(k) for k in actual[name]):
                self.add('pair', name, False, '承認時の名前の組か比較方法が異なる',
                         old=name, new=actual[name]['new'], approved_new=row['new'])
                continue
            with self.at(name):
                data = self.read(row, side)
                if data:
                    self.compare_file(row, side, data)

    def files(self):
        rows = self.expand()
        if self.stage == 'before':
            self.collisions(rows)
            names = {row['new'] for row in rows}
            for row in rows:
                if row['method'] == 'symlink':
                    with self.at(row['new']):
                        self.inspect(row['new'])
                        self.resolve(Path(row['new']).parent, row['target'])
            for ref in self.plan['references']:
                source = relative(ref['source'])
                with self.at(source):
                    self.inspect(source)
                    expected = relative(ref['expected'])
                    require(expected in names or self.approved, '予定の移行先にない参照')
                    if 'line' in ref:
                        require(type(ref['line']) is int and ref['line'] > 0, '参照の行番号が不正')
        if len({r['old'] for r in rows}) != len(rows):
            self.add('source', 'map.json', False, '同じ移行元を複数回指定している')
        if self.approved:
            self.compare_names(rows, 'old')
            if self.stage == 'copy':
                self.compare_names(rows, 'new')
            return self.approved
        snapshot = []
        for row in rows:
            with self.at(row['old']):
                data = self.read(row, 'old')
                if data:
                    snapshot.append({**row, **data})
                    self.add('source', row['old'], True, '移行元を読み取った', **row, sha256=data['sha256'])
        return dict(plan_sha256=self.plan_hash, files=snapshot)

    @contextmanager
    def at(self, location):
        self.location = location

        def failure(reason):
            path = self.location if location == 'map.json' else location
            self.add('unknown', path, None, reason)

        try:
            yield
        except Unknown as exc:
            failure(str(exc))
        except (KeyError, TypeError, AttributeError, IndexError, ValueError, OverflowError):
            failure('入力形式、文字コード、または値を確認できない')
        except (OSError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error, lzma.LZMAError):
            failure('ファイルまたは圧縮した文書を読み取れない')

    def links(self):
        refs = self.plan['references']
        if not refs:
            skip = self.plan.get('no_references', {})
            require(string(skip.get('scope')) and string(skip.get('reason')),
                    '参照が0件。調べた範囲と理由が必要')
            self.add('skip', 'map.json', True, '参照なし。調べた範囲と理由を記録済みのため対象外')
            return
        planned = {row['new']: row for row in self.approved['files']}
        old_names = {r['old'] for r in planned.values()}
        for index, ref in enumerate(refs, 1):
            label = f'references[{index}]'
            if isinstance(ref, dict) and string(ref.get('source')):
                label = ref['source']
                if type(ref.get('line')) is int:
                    label += f":{ref['line']}"
            with self.at(label):
                source = relative(ref['source'])
                expected = relative(ref['expected'])
                require(expected in planned, '行き先が承認した移行先にない')
                entry = self.inspect(source)
                if 'line' in ref:
                    require(entry == 'file', '参照元ファイルがないか種類が違う')
                    text = (self.root / source).read_text(encoding='utf-8')
                    target = markdown(text, ref['line'])
                else:
                    require(entry == 'symlink', '参照元がシンボリックリンクではない')
                    target = os.readlink(self.root / source)
                via = set()
                dest, exists = self.resolve(Path(source).parent, target, via)
                goal, present = self.resolve(Path(), expected, via)
                old_targets = sorted(via & old_names)
                row = planned[expected]
                right_kind = self.inspect(expected) == ('symlink' if row['method'] == 'symlink' else 'file')
                ok = exists and present and right_kind and dest == goal and not old_targets
                reason = f'予定 {expected}、実際 {dest}'
                if not right_kind:
                    reason += '。移行先の種類が予定と異なる'
                if old_targets:
                    reason += '。旧先を指している ' + '、'.join(old_targets)
                if not exists or not present:
                    reason += '。行き先が存在しない'
                self.add('link', label, ok, reason, old=row['old'], new=expected, actual=dest)


def markdown(text, number):
    """指定行にある一つの相対リンクを読む。例文や曖昧な行は推測しない。"""
    lines = text.splitlines()
    require(type(number) is int and 1 <= number <= len(lines), '参照元の行がない')
    line = lines[number-1]
    prefix = '\n'.join(lines[:number-1])
    # HTML の生テキストは終了タグのある行まで Markdown として解釈されない。
    raw = re.compile(r'<(pre|script|style|textarea)(?=[\s>]|$).*?(?:</\1\s*>[^\n]*|\Z)', re.I | re.S)
    require(not any(m.end() > len(prefix) for m in raw.finditer('\n'.join(lines[:number]))),
            'HTML 内の参照は未確認')
    require(not line.startswith(('    ', '\t')) and '`' not in line and '<!--' not in line
            and prefix.rfind('<!--') <= prefix.rfind('-->')
            and len(re.findall(r'^ {0,3}(?:`{3,}|~{3,})', prefix, re.M)) % 2 == 0,
            'コードやコメント内の参照は未確認')
    pattern = r'(?<![!\\])\[[^\[\]]*\]\(\s*(?:<([^<>]+)>|([^\s()<>]+))(?:\s+"[^"]*")?\s*\)'
    hits = re.findall(pattern, line)
    require(len(hits) == 1 and line.count('](') == 1, '指定行の相対リンクを一つに特定できない')
    value = re.split('[?#]', hits[0][0] or hits[0][1])[0]
    require(not re.search(r'%(?![0-9A-Fa-f]{2})', value), '相対リンクを解釈できない')
    return unquote(value, errors='strict')


def run(args):
    stage = args[0] if args and args[0] in ('before', 'copy', 'links') else 'unknown'
    check = Inspection(Path.cwd(), stage)
    output = dict(stage=stage, results=check.results)
    snapshot = None
    with check.at('map.json'):
        require(stage != 'unknown' and len(args) == 3, '引数は before|copy|links map.json root')
        check.root = Path(args[2]).resolve(strict=True)
        require(check.root.is_dir(), '対象フォルダーがない')
        check.load(Path(args[1]).absolute())
        if stage == 'links':
            check.links()
        else:
            snapshot = check.files()
    check.verify()
    if not check.results:
        check.add('unknown', 'map.json', None, '確認できた項目が0件')
    if stage == 'before' and all(row['passed'] for row in check.results):
        output['snapshot'] = snapshot
    return output


if __name__ == '__main__':
    report = run(sys.argv[1:])
    print(json.dumps(report, ensure_ascii=False).encode('utf-8', 'backslashreplace').decode('utf-8'))
    states = [r['passed'] for r in report['results']]
    sys.exit(2 if None in states else 1 if False in states else 0)
