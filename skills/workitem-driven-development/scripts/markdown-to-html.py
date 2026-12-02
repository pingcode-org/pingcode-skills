#!/usr/bin/env python3
"""把 Markdown 转成 PingCode 工作项描述可渲染的 HTML。

PingCode REST API 的 description 字段按原样存储并由网页端按 HTML 渲染，
不会把 Markdown 转成富文本；写入描述前先用本脚本转换，再 JSON 序列化发送。
评论（comments content）不支持 HTML 富文本，保持 Markdown/纯文本，不要用本脚本。

用法：
    python3 markdown-to-html.py body.md
    cat body.md | python3 markdown-to-html.py
    python3 markdown-to-html.py --force body.md   # 已含 HTML 也强制再转

只依赖 Python 3 标准库，覆盖工作项描述常用的 Markdown 子集。
"""

from __future__ import annotations

import html
import re
import sys

BLOCK_TAGS = re.compile(
    r"<(?:p|h[1-6]|ul|ol|li|div|blockquote|pre|table|tr|td|th|hr|br)\b", re.IGNORECASE
)

LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TASK_ITEM = re.compile(r"^\[([ xX])\]\s+(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
FENCE = re.compile(r"^\s*(```+|~~~+)\s*([\w.+-]*)\s*$")
HR = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")


def escape(text: str) -> str:
    return html.escape(text, quote=False)


class Inline:
    """行内语法转换；先摘出代码/链接，避免被后续规则二次处理。"""

    def __init__(self) -> None:
        self.stash: list[str] = []

    def keep(self, value: str) -> str:
        self.stash.append(value)
        return f"\x00{len(self.stash) - 1}\x00"

    def render(self, text: str) -> str:
        self.stash = []
        text = re.sub(
            r"`([^`\n]+)`",
            lambda m: self.keep("<code>" + escape(m.group(1)) + "</code>"),
            text,
        )
        text = re.sub(
            r"!\[([^\]]*)\]\(((?:[^()\s]|\([^()\s]*\))+)(?:\s+\"[^\"]*\")?\)",
            lambda m: self.keep(
                '<img src="%s" alt="%s">' % (html.escape(m.group(2), quote=True), html.escape(m.group(1), quote=True))
            ),
            text,
        )
        text = re.sub(
            r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)(?:\s+\"[^\"]*\")?\)",
            lambda m: self.keep(
                '<a href="%s">%s</a>'
                % (html.escape(m.group(2), quote=True), Inline().render(m.group(1)))
            ),
            text,
        )
        text = escape(text)
        text = re.sub(r"&lt;((?:https?|mailto):[^&\s]+)&gt;", r'<a href="\1">\1</a>', text)
        text = re.sub(r"\*\*([^\s*](?:.*?[^\s*])?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<!\w)__([^\s_](?:.*?[^\s_])?)__(?!\w)", r"<strong>\1</strong>", text)
        text = re.sub(r"~~([^\s~](?:.*?[^\s~])?)~~", r"<del>\1</del>", text)
        text = re.sub(r"(?<![*\w])\*([^\s*](?:.*?[^\s*])?)\*(?![*\w])", r"<em>\1</em>", text)
        text = re.sub(r"(?<!\w)_([^\s_](?:.*?[^\s_])?)_(?!\w)", r"<em>\1</em>", text)
        for index, value in enumerate(self.stash):
            text = text.replace(f"\x00{index}\x00", value)
        return text


def render_inline(text: str) -> str:
    return Inline().render(text)


def is_block_start(line: str) -> bool:
    return bool(
        FENCE.match(line)
        or HEADING.match(line)
        or HR.match(line)
        or LIST_ITEM.match(line)
        or line.lstrip().startswith(">")
    )


def render_table(lines: list[str], start: int) -> tuple[str, int]:
    rows: list[list[str]] = []

    def cells(line: str) -> list[str]:
        line = line.strip().strip("|")
        return [cell.strip() for cell in line.split("|")]

    rows.append(cells(lines[start]))
    index = start + 2
    while index < len(lines) and "|" in lines[index] and lines[index].strip():
        rows.append(cells(lines[index]))
        index += 1

    width = max(len(row) for row in rows)
    head, body = rows[0], rows[1:]
    out = ["<table><thead><tr>"]
    for cell in head + [""] * (width - len(head)):
        out.append(f"<th>{render_inline(cell)}</th>")
    out.append("</tr></thead><tbody>")
    for row in body:
        out.append("<tr>")
        for cell in row + [""] * (width - len(row)):
            out.append(f"<td>{render_inline(cell)}</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out), index


def render_list(lines: list[str], start: int, indent: int) -> tuple[str, int]:
    first = LIST_ITEM.match(lines[start])
    assert first is not None
    ordered = first.group(2)[0].isdigit()
    tag = "ol" if ordered else "ul"
    items: list[str] = []
    index = start
    while index < len(lines):
        match = LIST_ITEM.match(lines[index])
        if not match:
            break
        current = len(match.group(1).expandtabs(4))
        if current < indent:
            break
        if current > indent:
            nested, index = render_list(lines, index, current)
            if items:
                items[-1] += nested
            else:
                items.append(nested)
            continue
        if match.group(2)[0].isdigit() != ordered:
            break

        content = match.group(3).strip()
        task = TASK_ITEM.match(content)
        prefix = ""
        if task:
            prefix = "☑ " if task.group(1).lower() == "x" else "☐ "
            content = task.group(2)
        items.append(prefix + render_inline(content))
        index += 1

        # 缩进续行并入当前列表项
        while index < len(lines) and lines[index].strip():
            line = lines[index]
            if LIST_ITEM.match(line) or is_block_start(line):
                break
            if len(line) - len(line.lstrip()) <= indent:
                break
            items[-1] += "<br>" + render_inline(line.strip())
            index += 1

    return f"<{tag}>" + "".join(f"<li>{item}</li>" for item in items) + f"</{tag}>", index


def render_blockquote(lines: list[str], start: int) -> tuple[str, int]:
    inner: list[str] = []
    index = start
    while index < len(lines) and lines[index].lstrip().startswith(">"):
        inner.append(re.sub(r"^\s*>\s?", "", lines[index]))
        index += 1
    return "<blockquote>" + render_blocks(inner) + "</blockquote>", index


def render_blocks(lines: list[str]) -> str:
    out: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue

        fence = FENCE.match(line)
        if fence:
            marker, lang = fence.group(1), fence.group(2)
            index += 1
            code: list[str] = []
            while index < len(lines) and not re.match(r"^\s*" + re.escape(marker[0]) + r"{3,}\s*$", lines[index]):
                code.append(lines[index])
                index += 1
            index += 1  # 跳过结束围栏
            language = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            out.append(f"<pre><code{language}>{escape(chr(10).join(code))}</code></pre>")
            continue

        heading = HEADING.match(line)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{render_inline(heading.group(2).strip())}</h{level}>")
            index += 1
            continue

        if HR.match(line):
            out.append("<hr>")
            index += 1
            continue

        if index + 1 < len(lines) and "|" in line and TABLE_SEP.match(lines[index + 1]):
            table, index = render_table(lines, index)
            out.append(table)
            continue

        if line.lstrip().startswith(">"):
            quote, index = render_blockquote(lines, index)
            out.append(quote)
            continue

        if LIST_ITEM.match(line):
            indent = len(LIST_ITEM.match(line).group(1).expandtabs(4))  # type: ignore[union-attr]
            listing, index = render_list(lines, index, indent)
            out.append(listing)
            continue

        paragraph: list[str] = []
        while index < len(lines) and lines[index].strip() and not (
            paragraph and is_block_start(lines[index])
        ):
            if not paragraph and is_block_start(lines[index]):
                break
            paragraph.append(render_inline(lines[index].strip()))
            index += 1
        out.append("<p>" + "<br>".join(paragraph) + "</p>")

    return "".join(out)


def convert(markdown: str) -> str:
    return render_blocks(markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n"))


def looks_like_html(text: str) -> bool:
    head = text.lstrip()[:200]
    return head.startswith("<") and bool(BLOCK_TAGS.search(head))


def main() -> int:
    args = [arg for arg in sys.argv[1:]]
    force = "--force" in args
    args = [arg for arg in args if arg != "--force"]

    if len(args) > 1:
        print("用法：markdown-to-html.py [--force] [文件]", file=sys.stderr)
        return 2

    if args and args[0] != "-":
        with open(args[0], "r", encoding="utf-8") as handle:
            source = handle.read()
    else:
        source = sys.stdin.read()

    if not source.strip():
        print("输入为空", file=sys.stderr)
        return 1

    if not force and looks_like_html(source):
        sys.stdout.write(source)
    else:
        sys.stdout.write(convert(source))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
