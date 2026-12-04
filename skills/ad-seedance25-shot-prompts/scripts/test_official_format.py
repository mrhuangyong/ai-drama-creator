import unittest

from validate_prompt import validate


PROMPT = """【生成目标】
阿宁在旧仓库确认来人。

【参考素材职责】
@图片1提供阿宁的外貌。@图片2提供镜头顺序和调度。

【事件脚本】
镜头一：敲门声响起，阿宁看向门外。
镜头二：阿宁低声问{谁在外面？}，随即按住门把。

【保持一致】
保持阿宁的造型与持物状态。
"""


def schedule(seconds=15, label='一场01'):
    return f"""场号：{label}
镜头1（0—5秒，5秒）：阿宁听见敲门并回头。
镜头2（5—{seconds}秒，{seconds - 5}秒）：阿宁发问并按住门把。
对白（6—8秒，阿宁）：谁在外面？
"""


def css_prompt(seconds=15):
    return f"""```css
【生成目标】
阿宁在旧仓库确认来人。

【参考素材职责】
阿宁对应[@阿宁]，沿用五官、发型与服装。

【主体与关系】
阿宁站在门内，面向画左铁门。

【声音】
阿宁音色：@A restrained young female voice.

【事件脚本】
0-5秒：中景固定。<敲门声>结束时阿宁看向门外。
5-{seconds}秒：近景固定。阿宁低声问{{谁在外面？}}，结束时按住门把。

【保持一致】
保持阿宁的造型与持物状态。
```
"""


class OfficialFormatTests(unittest.TestCase):
    def test_plain_prompt_uses_schedule_for_both_versions(self):
        for seconds in (15, 30):
            with self.subTest(seconds=seconds):
                self.assertEqual(validate(PROMPT, seconds, schedule(seconds)), [])

    def test_a_single_prompt_can_omit_optional_sections(self):
        prompt = '【生成目标】\n阿宁关门。\n\n【事件脚本】\n她扣上门锁。'
        plan = '场号：一场01\n镜头1（0—15秒，15秒）：她扣上门锁。'
        self.assertEqual(validate(prompt, 15, plan), [])

    def test_collection_uses_the_same_unique_segment_labels_in_both_files(self):
        prompts = f'## 一场01\n{PROMPT}\n## 一场02\n{PROMPT}'
        schedules = schedule() + schedule(label='一场02')
        self.assertEqual(validate(prompts, 15, schedules), [])
        self.assertTrue(validate(prompts, 15, schedules.replace('一场02', '一场03')))

    def test_missing_schedule_or_wrong_duration_fails(self):
        self.assertTrue(validate(PROMPT, 15))
        self.assertTrue(validate(PROMPT, 30, schedule()))

    def test_missing_or_changed_dialogue_fails(self):
        for replacement in ('', '{谁在那边？}'):
            with self.subTest(replacement=replacement):
                self.assertTrue(validate(PROMPT.replace('{谁在外面？}', replacement), 15, schedule()))

    def test_overlapping_voice_or_over_budget_fails(self):
        overlap = schedule() + '旁白（7—10秒，旁白）：门外有风。'
        self.assertTrue(validate(PROMPT.replace('随即按住门把。', '旁白{门外有风。}'), 15, overlap))
        small_window = schedule().replace('6—8秒', '6—6.5秒')
        self.assertTrue(validate(PROMPT, 15, small_window))

    def test_event_timestamps_follow_the_same_schedule(self):
        timed = PROMPT.replace('镜头一：', '0–5 秒：').replace('镜头二：', '5–15 秒：')
        self.assertEqual(validate(timed, 15, schedule()), [])
        self.assertTrue(validate(timed.replace('5–15 秒', '6–15 秒'), 15, schedule()))
        self.assertTrue(validate(timed.replace('5–15 秒', '5.5–15 秒'), 15, schedule()))

    def test_alternate_ranges_and_empty_intervals_still_get_checked(self):
        for first, second in (('[0s–5s]：', '[6s–15s]：'), ('0–5：', '6–15：')):
            with self.subTest(first=first, second=second):
                timed = PROMPT.replace('镜头一：', first).replace('镜头二：', second)
                self.assertTrue(validate(timed, 15, schedule()))
        self.assertTrue(validate(PROMPT.replace('镜头一：敲门声响起，阿宁看向门外。', '0–15 秒：'), 15, schedule()))

    def test_dialogue_can_contain_literal_braces_verbatim(self):
        speech = '把 {编号} 填上，再输入一个右括号 }。'
        prompt = PROMPT.replace('谁在外面？', speech)
        plan = schedule().replace('6—8秒', '6—12秒').replace('谁在外面？', speech)
        self.assertEqual(validate(prompt, 15, plan), [])

    def test_rejects_wrappers_and_out_of_order_fields(self):
        self.assertTrue(validate(f'```text\n{PROMPT}```', 15, schedule()))
        self.assertTrue(validate(PROMPT.replace('【保持一致】', '【参考素材职责】'), 15, schedule()))
        self.assertTrue(validate(PROMPT.replace('【事件脚本】', '【镜头摘要】'), 15, schedule()))

    def test_untranscribed_audio_uses_a_window_without_inventing_words(self):
        prompt = PROMPT.replace('{谁在外面？}', '，沿用@音频1的原声')
        plan = schedule().replace('谁在外面？', '〔音频原声〕')
        self.assertEqual(validate(prompt, 15, plan), [])
        self.assertTrue(validate(PROMPT, 15, plan))

    def test_css_with_six_sections_matches_both_versions(self):
        for seconds in (15, 30):
            with self.subTest(seconds=seconds):
                self.assertEqual(validate(css_prompt(seconds), seconds, schedule(seconds)), [])

    def test_css_collection_uses_segment_titles_outside_fences(self):
        prompts = f'## 一场01\n{css_prompt()}\n## 一场02\n{css_prompt()}'
        self.assertEqual(validate(prompts, 15, schedule() + schedule(label='一场02')), [])

    def test_css_requires_sounds_and_every_event_on_the_timeline(self):
        css = css_prompt()
        for invalid in (
            css.replace('【声音】\n阿宁音色：@A restrained young female voice.\n\n', ''),
            css.replace('0-5秒：', '镜头一：'),
            css.replace('0-5秒：', '0-4秒：'),
        ):
            with self.subTest(invalid=invalid):
                self.assertTrue(validate(invalid, 15, schedule()))

    def test_css_interval_names_a_visible_end_state(self):
        for replacement in ('阿宁看向门外。', '结束时：'):
            with self.subTest(replacement=replacement):
                css = css_prompt().replace('结束时阿宁看向门外。', replacement)
                self.assertTrue(validate(css, 15, schedule()))

    def test_css_integer_interval_can_group_an_internal_half_second_cut(self):
        plan = schedule().replace(
            '镜头2（5—15秒，10秒）：阿宁发问并按住门把。',
            '镜头2（5—5.5秒，0.5秒）：切门把手。\n镜头3（5.5—15秒，9.5秒）：阿宁发问并按住门把。',
        )
        self.assertEqual(validate(css_prompt(), 15, plan), [])


if __name__ == '__main__':
    unittest.main()
