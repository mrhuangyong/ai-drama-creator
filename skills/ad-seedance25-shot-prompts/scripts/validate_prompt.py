"""Check Seedance prompt text and the corresponding internal timing plan.

This checks text structure and scheduled audio, not semantic source coverage,
actual speaking performance, asset availability, or model generation quality.
"""
import argparse
from decimal import Decimal
from pathlib import Path
import re
from typing import NamedTuple

FIELDS = ['场号', '风格', '场景', '站位参考', '角色声音', '镜头', '负面']
NUMBER = r'(\d+(?:\.\d+)?)'
FIELD = re.compile(r'^(' + '|'.join(FIELDS) + r')：(.*)$')
SHOT = re.compile(r'^镜头(\d+)（' + NUMBER + '—' + NUMBER + '秒，' + NUMBER + '秒）：(.+)$')
AUDIO = re.compile(r'^(对白|旁白|心声|画外音)（' + NUMBER + '—' + NUMBER + r'秒，([^）]+)）：(.+)$')
CSS_SECTIONS = ('生成目标', '参考素材职责', '主体与关系', '声音', '事件脚本', '保持一致')
PLAIN_SECTIONS = ('生成目标', '参考素材职责', '未采用素材', '主体与关系', '声音', '事件脚本', '保持一致')
CSS_BLOCK = re.compile(r'```css[ \t]*\n(.*?)\n```', re.S)
EVENT_INTERVAL = re.compile(
    r'^(?:[\[［]\s*)?' + NUMBER + r'\s*(?:秒|s)?\s*[-–—]\s*' + NUMBER
    + r'\s*(?:秒|s)?\s*(?:[\]］]\s*[：:]?|[：:])'
)
UNTRANSCRIBED = '〔音频原声〕'


class Speech(NamedTuple):
    start: Decimal
    end: Decimal
    kind: str
    count: int
    text: str


def check_timing(lines, seconds, err, voice=None):
    target = Decimal(seconds)
    shots = []
    audio = []
    for line in filter(None, lines):
        match = SHOT.fullmatch(line)
        if match:
            number, start, end, duration, _ = match.groups()
            start, end, duration = map(Decimal, (start, end, duration))
            if number != str(len(shots) + 1):
                err('镜号必须从1递增')
            if duration <= 0 or end - start != duration:
                err('镜头时长标签与起止时间不符')
            if start != (shots[-1][1] if shots else Decimal(0)):
                err('镜头时间轴存在空隙、重叠或未从0开始')
            shots.append((start, end))
            continue
        match = AUDIO.fullmatch(line)
        if match:
            kind, start, end, speaker, spoken = match.groups()
            start, end = map(Decimal, (start, end))
            if not Decimal(0) <= start < end <= target:
                err('语音起止越界或时长不为正')
            count = 0 if voice is None and spoken == UNTRANSCRIBED else sum(c.isalnum() for c in spoken)
            rate = 6 if kind in ('旁白', '心声') else 5
            if count > (end - start) * rate:
                err(f'{speaker}的{kind}有{count}个有效字符，超出语音窗口预算')
            if voice is not None and speaker not in voice:
                err(f'角色声音字段缺少{speaker}')
            audio.append(Speech(start, end, kind, count, spoken))
            continue
        err('镜头或语音行格式不可识别：' + line[:50])
    if not shots or shots[-1][1] != target:
        err(f'镜头须连续覆盖0至{seconds}秒，总时长恰好{seconds}秒')
    audio.sort(key=lambda cue: cue.start)
    for previous, following in zip(audio, audio[1:]):
        if following.start < previous.end:
            err('对白、旁白和心声共享时间轴，语音重叠')
    dialogue = sum(cue.count for cue in audio if cue.kind in ('对白', '画外音'))
    narration = sum(cue.count for cue in audio if cue.kind in ('旁白', '心声'))
    if dialogue > (80 if seconds == 15 else 160):
        err('对白总字数超段上限')
    if narration > (90 if seconds == 15 else 180):
        err('旁白与心声总字数超段上限')
    return shots, audio


def read_prompt_sections(text, err, css=False):
    names = []
    sections = {}
    current = None
    for line in (line.strip() for line in text.splitlines() if line.strip()):
        match = re.fullmatch(r'【([^】]+)】', line)
        if match and not (current == '事件脚本' and match[1].startswith('阶段')):
            current = match[1]
            names.append(current)
            sections[current] = []
        elif line.startswith(('#', '```', '~~~')):
            err('Prompt 正文应直接使用纯文本和【】段落标签')
        elif current is None:
            err('Prompt 正文须以【生成目标】开头')
        else:
            sections[current].append(line)
    if css:
        if names != list(CSS_SECTIONS):
            err('css 成稿须依次写【生成目标】【参考素材职责】【主体与关系】【声音】【事件脚本】【保持一致】')
    else:
        expected = [name for name in PLAIN_SECTIONS if name in sections]
        if names != expected or not {'生成目标', '事件脚本'} <= sections.keys():
            err('须含【生成目标】和【事件脚本】，其余段落按官方模板顺序各出现一次')
    for name, lines in sections.items():
        if not lines:
            err(f'【{name}】为空，请填写或省略可选段落')
    return sections.get('事件脚本', [])


def matches_speech(event_text, expected):
    remaining = event_text
    for speech in expected:
        before, opening, after = remaining.partition('{')
        if not opening or '}' in before or not after.startswith(speech + '}'):
            return False
        remaining = after[len(speech) + 1:]
    return '{' not in remaining and '}' not in remaining


def validate_official(text, seconds, schedule):
    if schedule is None:
        return ['官方格式须用 --schedule 提供内部计时稿']
    errors = []
    prompt_parts = re.split(r'^##[ \t]+(.+?)[ \t]*$', text, flags=re.M)
    prompt_labels = prompt_parts[1::2]
    prompts = prompt_parts[2::2] if prompt_labels else [text]
    plan_parts = re.split(r'^场号：([^\n]*)$', schedule, flags=re.M)
    labels = [name.strip() for name in plan_parts[1::2]]
    plans = plan_parts[2::2]
    if plan_parts[0].strip() or not labels or any(not name for name in labels) or len(labels) != len(set(labels)):
        errors.append('内部计时稿须以非空且唯一的场号分段')
    if ((prompt_labels and (prompt_parts[0].strip() or prompt_labels != labels))
            or len(prompts) != len(plans)):
        errors.append('成稿和计时稿的段数、段号及顺序须一致')

    for index, (prompt, plan) in enumerate(zip(prompts, plans), 1):
        def err(message):
            errors.append(f'第{index}段：{message}')

        fenced = CSS_BLOCK.fullmatch(prompt.strip())
        events = read_prompt_sections(fenced[1] if fenced else prompt, err, css=bool(fenced))
        shots, audio = check_timing([line.strip() for line in plan.splitlines()], seconds, err)
        expected = [cue.text for cue in audio if cue.text != UNTRANSCRIBED]
        if not matches_speech('\n'.join(events), expected):
            err('事件脚本中的发声原文和顺序须与计时稿一致，逐条用 {} 标注')

        intervals = [match for line in events if (match := EVENT_INTERVAL.match(line))]
        if fenced and (not intervals or len(intervals) != len(events)):
            err('css 的【事件脚本】每行须从一个连续时间段开始，例如 0-5秒：')
        if intervals:
            boundaries = {time for shot in shots for time in shot}
            previous_end = Decimal(0)
            for interval in intervals:
                start, end = map(Decimal, interval.groups())
                event = interval.string[interval.end():].strip()
                if not event:
                    err('正文时间段须在同行写明对应事件')
                elif fenced and not re.search(r'结束时[：:，,\s]*[^：:，,。！？\s]', event):
                    err('css 的每个时间段须以“结束时”写明可见状态')
                if (start != previous_end or start >= end or start not in boundaries or end not in boundaries
                        or any(time != time.to_integral_value() for time in (start, end))):
                    err('正文时间段须连续、采用整数秒并与内部镜头切点对齐')
                previous_end = end
            if previous_end != seconds:
                err(f'正文时间段须覆盖0至{seconds}秒')
    return errors


def chinese_number(n):
    if n < 10:
        return '一二三四五六七八九'[n - 1]
    if n < 20:
        return '十' + ('' if n == 10 else '一二三四五六七八九'[n % 10 - 1])
    return '一二三四五六七八九'[n // 10 - 1] + '十' + ('' if n % 10 == 0 else '一二三四五六七八九'[n % 10 - 1])


def validate_case(text, seconds):
    if seconds not in (15, 30):
        return ['目标时长只能是15或30秒']
    blocks = re.findall(r'```(?:swift|text)?\n(.*?)\n```', text, re.S)
    if not blocks:
        blocks = [text.strip()]
    errors = []
    shot_pattern = re.compile(r'^镜头([一二三四五六七八九十百0-9]+)：（(\d+(?:\.\d+)?)秒）(.+)$')
    for index, block in enumerate(blocks, 1):
        prefix = f'第{index}段：'
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 5 or not all(lines[k].startswith(name + '：') for k, name in enumerate(('风格', '场景', '站位参考'))):
            errors.append(prefix + '须以风格、场景、站位参考开头')
            continue
        if not lines[-1].startswith('负面：'):
            errors.append(prefix + '末行须为负面')
        total = Decimal(0)
        number = 0
        dialogue = narration = 0
        in_shots = False
        for line in lines[3:-1]:
            if not in_shots and re.match(r'^[^：]+声音：@.+$', line) and not line.startswith('角色声音：'):
                continue
            match = shot_pattern.match(line)
            if not match:
                errors.append(prefix + '不可识别的声音或镜头行：' + line[:35])
                continue
            in_shots = True
            ordinal, duration, body = match.groups()
            number += 1
            if ordinal != chinese_number(number):
                errors.append(prefix + '镜头须按中文数字从一递增')
            duration = Decimal(duration)
            if duration <= 0:
                errors.append(prefix + '镜头时长须为正')
            total += duration
            required = Decimal(0)
            for quote in re.finditer(r'“([^”]*)”|"([^"\n]*)"', body):
                spoken = quote.group(1) if quote.group(1) is not None else quote.group(2)
                count = sum(c.isalnum() for c in spoken)
                lead = body[max(0, quote.start()-12):quote.start()]
                rate = Decimal(6 if re.search(r'(旁白|心声)[^“”"]*$', lead) else 5)
                required += Decimal(count) / rate
                if rate == 6:
                    narration += count
                else:
                    dialogue += count
            if required > duration:
                errors.append(prefix + f'镜头{ordinal}混合语音超出镜头时长')
        if not number or total != seconds:
            errors.append(prefix + f'镜头总时长为{total}，应为{seconds}秒')
        if dialogue > (80 if seconds == 15 else 160) or narration > (90 if seconds == 15 else 180):
            errors.append(prefix + '段级语音字数超限')
    return errors


def validate(text, seconds, schedule=None):
    if seconds not in (15, 30):
        return ['目标时长只能是15或30秒']
    if schedule is not None or re.search(r'^【(?:生成目标|事件脚本)】', text, re.M):
        return validate_official(text, seconds, schedule)
    if re.search(r'^镜头[一二三四五六七八九十百]+：', text, re.M):
        return validate_case(text, seconds)
    errors = []
    lines = [x.strip() for x in text.splitlines() if x.strip() and not x.strip().startswith('```')]
    blocks = []
    for line in lines:
        if line.startswith('场号：'):
            blocks.append([])
        if not blocks:
            errors.append('代码块内首个字段须为场号')
            continue
        blocks[-1].append(line)
    if not blocks:
        return errors + ['未找到分段']
    ids = set()
    for index, block in enumerate(blocks, 1):
        label = block[0].split('：', 1)[1]
        prefix = f'第{index}段({label})'
        def err(message):
            errors.append(prefix + '：' + message)
        if not label or label in ids:
            err('场号为空或重复')
        ids.add(label)
        names, content = [], {}
        current = None
        for line in block:
            match = FIELD.match(line)
            if match:
                current, value = match.groups()
                names.append(current)
                content.setdefault(current, []).append(value)
            elif current:
                content[current].append(line)
        if names != FIELDS:
            err('七字段须各出现一次，按场号、风格、场景、站位参考、角色声音、镜头、负面排序')
        for name in FIELDS:
            if name != '镜头' and not ''.join(content.get(name, [])).strip():
                err(name + '为空')
        voice = '\n'.join(content.get('角色声音', [])).strip()
        _, audio = check_timing(content.get('镜头', []), seconds, err, voice=voice)
        if voice == '无' and audio:
            err('有语音时角色声音不能为无')
        if voice and voice != '无' and not audio:
            err('已声明角色声音但没有可校验的语音时间行')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--seconds', required=True, type=int, choices=(15, 30))
    parser.add_argument('--schedule', type=Path, help='官方格式成稿对应的内部计时稿')
    args = parser.parse_args()
    schedule = args.schedule.read_text(encoding='utf-8') if args.schedule else None
    errors = validate(args.file.read_text(encoding='utf-8'), args.seconds, schedule)
    if errors:
        for message in errors:
            print('FAIL:', message)
        return 1
    print(f'PASS: 提示词结构、镜头时长与混合语音预算通过（{args.seconds}秒版）；仍需人工核对原文覆盖和实际表演。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
