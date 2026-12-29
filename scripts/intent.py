"""Conservative, explainable team requests. Never inspect attached material."""
import re


DEEP = (r"跨模块|多个?模块|复杂|并发|死锁|疑难|架构|根因|深入思考|深度推理|重大|核心系统|"
        r"数据一致性|分布式|竞态|deadlock|race condition|cross.module|complex|architecture")
CRITICAL = r"重大商业决策|线上事故|生产故障|核心数据|资金|不可逆|全局架构|高风险|critical|incident"
ARCH = r"(?:全局|难回退|不可逆|重大).{0,8}架构(?:取舍|决策|选择|设计)?"
ESCALATE = r"复测仍失败|复测失败|多次失败|反复失败|结论冲突|证据冲突|仍未解决|再深入一档"

DECIDE = r"值不值得|值不值|是否值得|值得.{0,9}吗|要不要|该不该|是否应该|有没有必要|可不可行|靠不靠谱|能不能做|要投吗|worth (?:doing|pursuing|it)|should we"
SUBJECT = r"项目|创业|业务|产品|赛道|投资|合作|市场|方向|方案|融资|立项|新店|生意|渠道|project|proposal|business|partnership|product"
DEPTH = r"认真|仔细|研究|分析|评估|论证|明确.{0,4}建议|风险|利弊|不同角度|调研|决策|evaluate|assess|recommendation|second opinion"
CHOOSE = r"(?:选题|创意|方案|方向|候选|题目).{0,20}(?:最值得|选哪|挑哪|哪个更|哪一个|推荐一个|选一个|选出一个)"
LOCAL = r"只(?:在当前|要你|让你|问进度|看状态)|(?:不|别|无需)(?:再|去)?(?:用|找|问|派|叫|开)(?:其他|别的|第二个|另一个|新|多个)(?:模型|人|AI|会话)|你自己(?:来|想|做|回答)|不用(?:分工|派单|其他模型)|(?:不要|别|不必|不需要|无需|不)(?:再)?(?:找|叫|请|用|让)?(?:其他|另一个|别的|第二个|多个|多)?(?:模型|助手|AI|人|讨论|分工|复核|派单)|只(?:改|润色|翻译)这|(?:补|重发|确认|交|提交|核对)(?:一下|原任务的|一份|正式|完成|结束|原)*(?:回执|结束回报|完成回报)|别再派单|只在这里(?:做|回答)|不用讨论|no other (?:sessions|models)|do not delegate"
RESUME = r"(?:接着|继续|沿用|接上).{0,14}(?:原稿|昨[天晚]|上次|之前|第三稿|第.版|原会话|这份|那份)|(?:昨天|上次|之前|旧稿|原稿|第.稿).{0,16}(?:继续|接着|接上)"
PROGRESS = r"(?:进度|进展|状态)(?:到哪|怎么样|如何|呢|怎样|查询)|(?:查下|查一下|只问|只告诉我|现在什么).{0,5}(?:进度|进展|状态)|做到哪|到哪一步"
SMALL = r"这行|该行|日志|按钮|错别字|单测|变量|改名|拼写|加个注释"
TEAM = r"互相(?:讨论|质疑)|各自(?:想|判断)|碰撞|辩论|交叉质疑|两边.{0,6}讨论|多模型讨论|不同模型.{0,8}讨论|正反双方|第二意见|second opinion"
REVIEW = r"(?:再|另外|另|换|找).{0,12}(?:人|模型|AI|助手).{0,7}(?:看一遍|看看|过一遍|检查|把关|找错|把把关|挑毛病)"


def unquote(text):
    return re.sub(r'“[^”]*”|「[^」]*」|"[^"]*"|‘[^’]*’|`[^`]*`', ' ', text)


# Ordinary work stays with the coordinator. These signals justify a preview,
# never a launch. A casual choice alone doesn't need two independent answers.
COLLABORATION = (r"分头|分工|分开查|独立(?:核对|复核|审核|审查|检查|评审)|交叉检查|"
                 r"(?:再|并|然后)(?:请人)?(?:复核|复审|评审)|另一个(?:模型|会话)|"
                 r"independent (?:review|check)|cross.check|another model")


def needs_preview(clean, signal):
    if signal in ("debate", "second_pass"):
        return True
    if signal == "decision" and not re.search(CHOOSE, clean, re.I):
        return True
    if re.search(COLLABORATION, clean, re.I):
        return True
    # Mentioning a hard topic in a summary doesn't make the summary hard.
    if re.search(r"解释|什么是|是什么意思|翻译|润色|摘要|总结|概括|summarize|explain|translate", clean, re.I):
        return False
    return any(re.search(pattern, clean, re.I) for pattern in (DEEP, CRITICAL, ESCALATE))


def intent(text):
    clean = unquote(text)
    def has(pattern):
        return bool(re.search(pattern, clean, re.I))
    if has(LOCAL) or has(PROGRESS):
        return "local"
    if has(RESUME):
        return "continuation"
    if has(TEAM):
        return "debate"
    if has(REVIEW):
        return "second_pass"
    if has(SMALL) or has(r"翻译|润色|改写|词义|例句|是什么意思|如何提问|怎么说|标题怎么写|translate|rephrase"):
        return None
    if has(CHOOSE) or (has(SUBJECT) and has(DECIDE) and has(DEPTH)):
        return "decision"
    return None
