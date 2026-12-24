"""Typeset the course report on Windows with PyMuPDF and Microsoft YaHei."""
from pathlib import Path
import pymupdf as pdf
import json
import os
from core.analysis import SETS,read,derive
from sensitivity import audit
os.chdir(Path(__file__).parent)
Path('cache').mkdir(exist_ok=True)
doc=pdf.open()
fonts=[pdf.Font(fontfile='C:/Windows/Fonts/'+f+'.ttc') for f in ['msyh','msyhbd']]
def color(s):return tuple(bytes.fromhex(s)[i]/255 for i in range(3))
ink=color('132E43');teal=color('00776D');muted=color('475F74');light=color('F0F5F7');mint=color('E3F4EF');red=color('B44329');white=(1,1,1)
def box(x,y,w,h,c):
    p.draw_rect((x,y,x+w,y+h),color=None,fill=c)
def line(x,y,s,size=11,c=ink,b=0,align=0):
    width=fonts[b].text_length(s,fontsize=size)
    x-=width*align
    if x+width>582 or x<10:print('overflow',len(doc),s)
    p.insert_text((x,y),s,fontname='W'+str(b),fontsize=size,color=c)
def para(y,s,x=43,w=507,size=11,dy=19,c=ink):
    buf=''
    for ch in s:
        if fonts[0].text_length(buf+ch,fontsize=size)>w and ch not in '，。；、）”？':
            line(x,y,buf,size,c);buf='';y+=dy
        buf+=ch
    if buf:line(x,y,buf,size,c)
    return y+dy
def page(tag,title):
    global p
    p=doc.new_page(width=595,height=842)
    for i,f in enumerate(fonts):p.insert_font(fontname='W'+str(i),fontbuffer=f.buffer)
    line(43,41,'REVERSAL  /  AGENT    2.0     +     人工智能导论',9,teal,1)
    line(552,41,tag,9,muted,1,1)
    box(43,55,509,1,teal)
    line(43,101,title,24,ink,1)
    box(43,792,509,1,light)
    line(43,812,'智能体自进化算法探索     /     课程项目报告',8,muted)
    line(552,812,f'{len(doc):02}     /     10',9,teal,1,1)
def sub(y,s):
    line(43,y,s,14,teal,1)
def note(y,s,h=67):
    box(43,y,509,h,mint);box(43,y,3,h,teal)
    if para(y+23,s,55,480,10.6,18)>y+h+10:print('long note',len(doc))
def table(y,heads,rows,xs,hi=(),dy=30):
    for i,row in enumerate([heads]+rows):
        box(43,y,509,dy,ink if i==0 else mint if i in hi else light if i%2 else white)
        for x,s in zip(xs,row):line(x,y+dy*.66,s,10,white if i==0 else teal if i in hi else ink,int(i==0 or i in hi))
        y+=dy
    return y
runs={k:read(k) for k in SETS}
res={k:derive(v) for k,v in runs.items()}
names=dict(gsm='GSM8K',hot='HotpotQA',svamp='SVAMP',aime='AIME')
order=['gsm','svamp','hot','aime']
methods={'none':'无经验','Naive':'追加全部反思','Recent':'最近反思','Retrieve':'相似度检索','ACE':'ACE 适配版','Refine':'Self-Refine','A':'仅 A','B':'仅 B','AB':'A + B','global':'全局选择','context':'直接分组','interaction':'仅查交互','switch':'仅查胜负','dual':'双判据','V2':'V2 完整策略'}
def metric(k,m='V2'):return res[k]['metrics'][m]
def percent(v):return f'{100*v:.2f}%'
def scoretable(y,keys):
    return table(y,['策略']+[names[k] for k in order],[[methods[m]]+[percent(metric(k,m)['mean']) for k in order] for m in keys],[54,191,286,380,486],(len(keys),),27)
def axes(y):
    for i in range(4):box(43,y+i*17,3,12,teal if i<2 else red)
def steps(y,items):
    for i,(name,desc) in enumerate(items):
        x=43+130*i
        box(x,y,119,66,teal if i==2 else light)
        line(x+10,y+25,name,11,white if i==2 else ink,1)
        line(x+10,y+48,desc,9,white if i==2 else muted)
def sumfield(field):return sum(z[field] for z in res.values())
page('01   /   摘要','智能体何时该放下旧经验？')
line(43,136,'情境感知的经验交互与策略反转检测',16,teal,1)
para(182,'同一道应用题，智能体不用经验时答错了，单用两条经验中的任何一条也答错了。把它们合在一起，答案却对了。我们希望知道，这样的组合能否在下一道题继续发挥作用。')
for i,(a,b) in enumerate([('04','公开基准'),('200','不同样本'),('80','独立测试题'),('15','方法与配置')]):
    x=43+129*i
    box(x,257,122,80,mint if i==2 else light)
    line(x+12,293,a,23,teal,1)
    line(x+12,318,b,10,muted)
sub(391,'不同任务上的表现')
scoretable(414,['none','ACE','Refine','V2'])
line(43,573,'HotpotQA 为答案词级 F1，其余三列为数值准确率。每列测试题数为 20。',9,muted)
para(611,'智能体先从六道题中提炼经验，再用配对试验比较四种配置。它既检查组合的交互效应，也检查两种策略的胜负是否随题型互换。两种证据都不足时，允许不使用经验。')
note(704,'在这批题上，V2 的优势并不稳定。尤其在 HotpotQA，一个年份区间的写法就能改变 5 个百分点的差距。我们的分析同时检查了模型选择、评分方式和学习成本。',66)
page('02   /   研究动机','把两条经验放在一起，再看一次')
para(144,'以 SVAMP 的一条应用题为例。丹尼新得到 29 个瓶盖，现有 42 个，另有包装纸数量作为干扰。题目要问的是他原来有多少个瓶盖。正确计算为 42 − 29 = 13。')
sub(211,'候选规则来自同类题的历史反思')
para(242,'A 关注初始量和最终量之间的差值。B 提醒计算比率或总量时核对总数与单项的关系。以下数字为模型提交值，保留了出错的方向。')
for i,(name,ans) in enumerate([('不用经验','71'),('仅用 A','71'),('仅用 B','71'),('两条合用','13')]):
    x=43+129*i
    box(x,295,122,85,light if i<3 else mint)
    line(x+11,320,name,10,muted)
    line(x+11,360,ans,23,red if i<3 else teal,1)
    line(x+106,360,'错' if i<3 else '对',11,ink,1,1)
line(43,401,'样本 svamp392。相同题目、模型与工具，每次改变可见经验。',9,muted)
sub(450,'另一个问题里，加一条经验并没有更多收益')
para(482,'GSM8K 的 gh455 要求购买足够的盆栽土。十个花坛共需 320 立方英尺，每袋 2 立方英尺，单价 12 美元。正确费用是 1,920 美元。模型不用经验时回答 192，另三种配置都答对。')
table(548,['案例','无','A','B','AB','交互差分'],[['瓶盖数量','0','0','0','1','+1'],['花坛用土','0','1','1','1','−1']],[54,198,264,338,409,474],(),29)
note(679,'负交互也可能来自重复帮助。两例的候选内容不同，不能据此宣称同一对规则发生反转。真正的反转检验只在同一基准、同一对候选的两个情境之间进行。',76)
page('03   /   学习流程','从答题反馈到可更新的经验库')
para(143,'课堂 ACE 将解题、反思和整理分开 [1, 2]。V2 沿用这一思路，并在使用经验前加入对照评估。整个过程更新外部记忆与选择策略，不训练模型参数。')
steps(208,[('01   生成','6 道题逐题反馈'),('02   归纳','按情境提炼 A、B'),('03   学习','24 道题四组对照'),('04   留出','20 道题冻结测试')])
sub(321,'每道种子题都留下一个版本')
para(351,'先读取当前经验库解题，再向反思模块提供本题预测和正确答案。整理模块把反思改写成一条通用指令。候选含数字、网址或有效单词过少时过滤；与已有条目的词集合重叠度达到 0.60 时去重。')
para(430,'每条已展示经验的累计值增加本次得分减 0.5。排序值为累计值除以展示次数加 2，最多保留四条。该更新只近似反映整本手册的表现，不把它解释为单条经验的因果贡献。')
sub(514,'如何产生两条候选')
para(545,'每类三条原始反思再交给模型，要求抽去专有实体与具体数字，写成一条有条件的操作规则。若归纳失败，回退到经验库中优先匹配同类的条目。检索对照使用题干词集的 Jaccard 相似度。')
table(615,['任务','原始反思','过滤或去重','最终库容量','成功归纳'],[[names[k],'6',str(sum(e['status']!='accepted' for e in runs[k]['seeds'])),str(len(runs[k]['book'])),str(sum(e['synthesized'] for e in runs[k]['pair']))+' / 2'] for k in order],[54,169,265,373,475],(),26)
line(43,767,'每轮版本、评分与候选原文均可在离线展示页中查看。',9,muted)
page('04   /   策略','两个判据，分别回答两个问题')
sub(153,'一   /   AB 的额外收益是否改变符号？')
para(183,'在同一题上分别运行无经验、仅 A、仅 B 和 AB。记得分为 s。借鉴 MeClear 的二阶非加性分析 [3]，在空背景上求题型 g 的平均交互值。')
box(43,235,509,50,mint)
line(297,266,'I(g) = mean [ s(AB) − s(A) − s(B) + s(无) ]',14,teal,1,.5)
para(319,'交互值为正表示合用超出简单相加的预期。它不保证 AB 绝对得分最高。技能图研究也提醒我们，同一组经验可能包含重复与依赖关系 [4]。')
sub(403,'二   /   两个赢家的胜负是否互换？')
para(434,'两个情境分别选出学习均分最高的配置 X、Y。若赢家不同，固定这个顺序，计算各情境下 s(X) − s(Y) 的平均值。即使交互值没有变号，直接比较也可能发现应该切换。')
sub(517,'什么时候才能触发切换？')
para(547,'每类至少 12 道题，按题配对重采样 2,000 次。任一判据的两组 95% 百分位区间严格分居零两侧时，采用各自赢家，否则选总体赢家。打平时依次优先无、A、B、AB。')
para(618,'最后检查所选配置相对无经验的组内收益。若收益不为正，就在该情境停用经验。这个机制允许智能体拒绝可能无用的提示。')
note(691,'学习集同时用来选赢家和估计区间，所以这是保守的决策规则，不是正式显著性检验。报告只用冻结后的独立测试题描述成绩。',71)
page('05   /   实验协议','比较时，哪些条件保持一致？')
para(141,'使用 GLM-4-Flash，温度 0.2，单次输出最多 240 tokens。每个基准按可见题干划分两个情境，每类固定抽取 3 道种子题、12 道学习题和 10 道留出题。排除 V1 已评测题号。')
table(216,['任务','分组依据','划分来源','评分'],[['GSM8K','是否命中比率词','训练 / 测试','数值准确率'],['SVAMP','是否命中比率词','按题干去重后自划分','数值准确率'],['HotpotQA','是否命中比较词','训练 / 开发','答案词级 F1'],['AIME','计数或概率词','课堂题库自划分','数值准确率']],[54,152,300,452],(),31)
para(403,'例如 each、per 归入比率类，both、earlier 归入比较类。这种近似分组可在看答案前完成，但会误分。GSM8K 和 HotpotQA 取固定文件前缀。结果不能外推为完整测试集成绩。')
sub(487,'对照方法享有相同的题目和工具')
para(518,'数值题用受限四则运算求值，问答题用老师的 BM25 取前三个段落。格式无效时统一重试一次，仍无效计零。不执行模型返回的任意程序。')
para(578,'对照包括无经验、追加全部反思、只用最近一条、检索最相似的一条、ACE 适配版和 Self-Refine 单轮版 [5]。ACE 使用整理后的完整手册。Self-Refine 在无经验初答上生成反馈，再改答一次，不读取标准答案。')
note(695,'实际运行 8 种直接配置及 1 轮自修订。选择策略共享同题同配置的输出，对照表的 15 行包括策略回放和消融配置，不等于 15 个独立算法。',67)
page('06   /   留出实验','四个基准，六种对照方法')
para(144,'所有方法都在相同的测试题上比较。HotpotQA 报告词级 F1，其他任务报告准确率。每道数值题相当于五个百分点，少数题目就能改变排序。')
scoretable(204,['none','Naive','Recent','Retrieve','ACE','Refine','V2'])
sub(464,'与 ACE 适配版逐题配对')
table(487,['任务','胜 / 平 / 负','分差（百分点）','95% 区间'],[[names[k],' / '.join(map(str,metric(k,'ACE')['wtl'])),f"{metric(k,'ACE')['diff']*100:+.2f}",'  至  '.join(f'{v*100:.2f}' for v in metric(k,'ACE')['ci'])] for k in order],[54,176,303,437],(),29)
para(666,'比较时用 V2 得分减 ACE 得分。每个任务配对重采样 5,000 次，未纳入模型重复生成的波动。HotpotQA 的提升和 SVAMP 的下降都不能外推为稳定的跨任务规律。')
line(43,761,'原始预测与标签保存在 results 下的四个 JSON 文件中。',9,muted)
page('07   /   决策回放','经验库增长后，选择也会改变')
sub(151,'SVAMP   /   两类题的选择过程')
para(180,'按预先确定的学习题顺序，依次取前 2、6、12、18、22 和 24 道重建选择。下图显示当时采用的规则。灰色代表停用经验，绿色代表采用 B。')
for i,z in enumerate(res['svamp']['curve']):
    x=148+i*67
    line(x+28,245,str(z['n'])+' 题',10,muted,0,.5)
    for j,g in enumerate(['quantity','rate']):
        y=261+j*43
        v=z['choice'][g]
        box(x,y,59,36,light if v=='none' else mint)
        line(x+30,y+23,'无' if v=='none' else v,11,teal,1,.5)
line(45,284,'一般数量',11,ink,1)
line(45,327,'比率词命中',11,ink,1)
para(377,'第 6 题后，只有比率类采用 B。第 22 题后，两类都采用 B。早期变化来自组内收益检查；只有每类满 12 题才允许检验反转。')
sub(463,'同一对候选在两类题中的交互值')
for j,k in enumerate(order):
    y=505+j*43
    line(44,y+15,names[k],10,ink,1)
    for i,(g,z) in enumerate(runs[k]['policy']['groups'].items()):
        x=153+199*i
        box(x,y-3,191,30,mint if z['effect']>0 else light if z['effect']==0 else color('FAEEE8'))
        line(x+9,y+16,g,10,muted)
        line(x+180,y+16,f"{z['effect']:+.3f}",11,ink,1,1)
note(704,'这些值是学习集的平均差分。反转判定还要看区间是否跨零。公开任务中没有出现满足条件的稳定反转。',62)
page('08   /   消融','去掉判据，结果会变化吗？')
scoretable(143,['none','A','B','AB','global','context','interaction','switch','dual','V2'])
para(473,'本轮两种判据都未触发。表中多行相同是因为它们复用了相同的决策和输出。SVAMP 上 AB 的测试分数高于 B，但训练阶段总体最优为 B。用留出成绩改选 AB 会泄露测试信息。')
sub(562,'用已知答案的两个构造检查判据')
table(584,['三元组操作','全局','仅查交互','仅查胜负','V2'],[['两种等价去重','50%','100%','100%','100%'],['互补排序约束','50%','50%','100%','100%']],[55,204,282,385,493],(),28)
para(699,'每种构造用 16 对学习题、16 对测试题。目标是区分有序和无序三元组。先后加 a ≤ b 和 b ≤ c 时，两个情境的交互值同为 +1，但最佳操作相反。程序验证了胜负判据能补上这个缺口。构造题不参与公开任务成绩。')
page('09   /   成本与误差','一次学习的成本，要多少题才能摊薄？')
para(142,'表中以 tokens 计。前置成本包括种子题、反思、整理、归纳和四组探索。每种方法单独估计部署成本，重用的调用不重复计入实验总量。')
table(197,['任务','V2 前置','V2 测试','V2 合计','ACE 合计','无经验'],[[names[k]]+[f"{v:,}" for v in (metric(k)['setup'],metric(k)['cost'],metric(k)['full'],metric(k,'ACE')['full'],metric(k,'none')['full'])] for k in order],[53,155,236,312,391,475],(),30)
para(380,f"本轮共记录 {sumfield('calls'):,} 次有返回的调用，合计 {sumfield('tokens'):,} tokens。超时且没有返回用量的请求不在其中。HotpotQA 的 V2 测试成本和无经验相同，因此即使继续使用该策略，也无法靠节省推理用量收回前置成本。")
sub(481,'AIME   /   输出格式和解题难度')
a=metric('aime')
para(511,f"V2 在 20 道 AIME 测试题中有 {a['retry']} 道需要重试，重试后仍有 {a['invalid']} 道无法解析。学习阶段四种配置全为零分，无法识别有用经验。有限的生成长度和竞赛题难度都可能影响结果。")
sub(601,'HotpotQA   /   一个连字符的影响')
para(630,'样本 dev404 的标准答案是 1963 to 1991，ACE 输出 1963-1991。课堂评分器删除连字符后把两个年份连成一个词，得到零分。仅对四位数年份区间统一写法后，ACE 从 51.79% 升到 56.79%，V2 仍为 59.64%。')
line(43,753,'此项事后敏感性检查只用于解释误差，未改变主表或已冻结的策略。',9,muted)
page('10   /   结论与复核','把拒绝经验也作为一种选择')
para(151,'四个公开任务没有证明双重检测能稳定提高成绩。最有用的证据来自两处：受控题揭示交互变号和最佳选择改变可以分离；公开题显示，模型从少量反思中提炼的规则常常过于具体，使用更多经验可能只会增加成本。')
sub(252,'下一轮如何验证')
para(284,'扩大独立学习样本，在不同随机种子下重复生成；分开用于提名赢家和估计区间的题目。对反复出现的规则，可先验证收益再追加探索预算。当前分组依赖关键词，无法涵盖所有推理类型。')
sub(382,'离线复核')
para(411,'python main.py 从逐题预测重建经验版本、学习决策和各项分数。python controls.py 验证受控构造。双击 dashboard/index.html 可以切换任务、追踪选择并逐题查看预测。')
sub(504,'资料与实现来源')
refs=[('课程代码与 AIME 题库','https://gitee.com/jswrt/class-20261222'),('Agentic Context Engineering','https://arxiv.org/abs/2510.04618'),('MeClear · 交互差分','https://arxiv.org/abs/2609.09115'),('SkillDAG · 技能关系','https://arxiv.org/abs/2606.03056'),('Self-Refine · 自反馈修订','https://arxiv.org/abs/2303.17651'),('GSM8K','https://github.com/openai/grade-school-math'),('SVAMP','https://github.com/arkilpatel/SVAMP'),('HotpotQA','https://hotpotqa.github.io/')]
for i,(s,url) in enumerate(refs):
    y=536+i*25
    line(44,y,f'[{i+1}]   '+s,10,teal)
    line(551,y,url.split('://')[1],8.3,muted,0,1)
    p.insert_link({'kind':pdf.LINK_URI,'from':pdf.Rect(43,y-13,552,y+4),'uri':url})
line(43,767,'项目使用 AI 辅助设计、开发与写作。模型调用与确定性构造分别记录。',9,muted)
doc.set_metadata({'title':'智能体何时该放下旧经验？ · ReversalAgent V2'})
doc.subset_fonts()
Path('report').mkdir(exist_ok=True)
doc.save('report/ReversalAgent-V2.pdf',garbage=4,deflate=True)
doc.close()
d=pdf.open('report/ReversalAgent-V2.pdf')
sheet=pdf.Pixmap(pdf.csRGB,pdf.IRect(0,0,1000,570),False)
sheet.clear_with(255)
for j,pg in enumerate(d):
    assert '智能体自进化' in pg.get_text()
    pix=pg.get_pixmap(matrix=pdf.Matrix(.33,.33))
    pix.set_origin(200*(j%5),285*(j//5))
    sheet.copy(pix,pix.irect)
sheet.save('cache/pages.png')
