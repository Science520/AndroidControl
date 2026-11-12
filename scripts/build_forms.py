from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
def choices(name, title, values, multiple=False):
    return '<Header value="' + escape(title, {'"':'&quot;'}) + '"/><Choices name="' + name + '" toName="screen" choice="' + ('multiple' if multiple else 'single-radio') + '">' + ''.join('<Choice value="' + v + '"/>' for v in values) + '</Choices>'
def text(name, title, rows=2):
    return '<Header value="' + escape(title, {'"':'&quot;'}) + '"/><TextArea name="' + name + '" toName="screen" editable="true" transcription="true" maxSubmissions="1" rows="' + str(rows) + '"/>'
for review in [False, True]:
    s = '''<View>
<Header value="AndroidControl · 同屏双意图 / 四条完整指令" size="2"/>
<Text name="source_summary" value="$source_summary"/>
<Header value="仅看原图与当前一句指令应能确定目标；蓝色 A、红色 B。先检查，再画框和点。" size="5"/>
<View style="display:flex; gap:24px; align-items:flex-start; flex-wrap:wrap;">
<View style="flex:1; min-width:300px; position:sticky; top:12px;">
<Image name="screen" value="$image" zoom="true" zoomControl="true" rotateControl="false" maxHeight="760"/>
<RectangleLabels name="target_boxes" toName="screen" canRotate="false" strokeWidth="2">
<Label value="A_target" background="#2563eb"/><Label value="B_target" background="#dc2626"/>
</RectangleLabels>
<KeyPointLabels name="target_points" toName="screen" strokeWidth="4">
<Label value="A_click" background="#2563eb"/><Label value="B_click" background="#dc2626"/>
</KeyPointLabels>
<Header value="A/B 各一个框＋一个代表点击点；点放框内。不同坐标不等于不同动作。" size="5"/>
</View>
<View style="flex:1.2; min-width:350px;">
'''
    s += choices('status', '初标状态（坏样本可直接拒绝，无需补齐四句）', ['draft','submitted','needs_review','needs_context','rejected'])
    s += choices('language','四句指令语言（默认沿用来源语言；英文核心与中文分开导出）',['en','zh','other'])
    for intent in ['a', 'b']:
        for n in [1, 2]:
            s += text(f'instruction_{intent}{n}',f'{intent.upper()}{n} · 完整自然指令（同一意图的两句必须同义）')
            s += choices(f'origin_{intent}{n}', f'{intent.upper()}{n} 文本来源', ['source_exact','human_paraphrase','human_counterfactual','source_correction'])
        s += text(f'evidence_{intent}', f'{intent.upper()} 可见证据与目标身份（不能仅引用隐藏树属性）')
        s += choices(f'target_origin_{intent}', f'{intent.upper()} 目标来源（B 请选择 manual_visible_grounding）', ['manual_visible_grounding','source_action_observed'])
    s += choices('contrast_type','对比类型：对象 / 属性 / 功能 / 空间 / 条件或范围 / 其他',['object','attribute','function','spatial','condition_or_scope','other'])
    s += text('decisive_difference','真正改变动作选择的语言差异')
    s += choices('semantics','人工语义核对：逐项检查；勾选只记录判断，不是程序证明', ['a_paraphrases_equivalent','b_paraphrases_equivalent','action_sets_distinct','screen_sufficient','targets_checked'],True)
    s += choices('confidence','置信等级：个人判断，非校准概率',['high','medium','low'])
    s += choices('reason_codes','拒绝 / 待核查理由（可多选）',['unreadable','target_not_visible','ambiguous','possibly_disabled','hidden_history','same_control','requires_changed_screen','reference_conflict','operability_uncertain','source_correction','other'],True)
    s += text('notes','备注 / source correction（保留原始记录）',3)
    if review:
        s += '<Header value="固定 checkpoint 复核：提交前明确选择决策与复核方式。" size="3"/><Text name="review_reference" value="$review_reference"/>'
        s += choices('review_decision','人工复核决策',['approved','needs_review','needs_context','rejected'])
        s += choices('review_type','复核方式：同一人必须 self_review',['self_review','independently_reviewed'])
    s += '''</View></View>
<Collapse><Panel value="源轨迹参考（默认折叠；不是四变体共同输入）">
<Text name="reference_notice" value="$reference_notice"/>
<Header value="原 goal" size="5"/><Text name="goal_original" value="$goal_original"/>
<Header value="原 step instruction（若复制为 A1，仍须人工确认）" size="5"/><Text name="step_instruction_original" value="$step_instruction_original"/>
<Header value="原动作" size="5"/><Text name="action_original_display" value="$action_original_display"/>
<Header value="树辅助提名（不是可见证据的替代品）" size="5"/><Text name="tree_display" value="$tree_display"/>
<Header value="源记录定位" size="5"/><Text name="source_locator" value="$source_locator"/>
</Panel></Collapse></View>'''
    name = 'review.xml' if review else 'initial.xml'
    (ROOT / 'label_config' / name).write_text(s)
    (ROOT / 'src/androidcontrol_annotation/resources' / name).write_text(s)
