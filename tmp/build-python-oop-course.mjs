import fs from 'node:fs/promises';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const OUT='F:/Projects/MyAssistant/outputs/python-oop-ai-code-120min.pptx';
const QA='F:/Projects/MyAssistant/tmp/python-oop-qa';
await fs.mkdir(QA,{recursive:true}); await fs.mkdir('F:/Projects/MyAssistant/outputs',{recursive:true});
const p=Presentation.create({slideSize:{width:1280,height:720}});
const C={blue:'#4285F4',ink:'#202124',muted:'#5F6368',line:'#DADCE0',soft:'#F1F3F4',white:'#FFFFFF',red:'#D93025',green:'#188038'};
const font='Microsoft YaHei'; const mono='Consolas';
function box(s,x,y,w,h,fill='none',line='none',r='none'){return s.shapes.add({geometry:r==='round'?'roundRect':'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:line,width:line==='none'?0:1},borderRadius:r==='round'?'rounded-xl':undefined});}
function txt(s,t,x,y,w,h,size=24,bold=false,color=C.ink,fontFamily=font){const q=box(s,x,y,w,h);q.text=t;q.text.style={fontSize:size,bold,color,fontFamily,verticalAlignment:'middle'};return q;}
function chrome(s,title,section='PYTHON OOP'){s.background.fill=C.white;box(s,0,0,1280,92,C.blue);txt(s,title,52,17,1120,58,30,false,C.white);txt(s,section,52,674,900,24,12,true,C.muted);}
function titleSlide(title,sub,ey='PYTHON 基础入门'){const s=p.slides.add();s.background.fill=C.blue;txt(s,ey,56,62,900,32,16,true,C.white);txt(s,title,56,212,1080,150,50,false,C.white);txt(s,sub,56,390,1000,72,22,false,C.white);box(s,1170,640,110,80,C.white);return s;}
function section(title,sub){const s=p.slides.add();s.background.fill=C.blue;txt(s,sub,56,70,1000,32,16,true,C.white);txt(s,title,56,230,1040,180,54,false,C.white);return s;}
function bullets(title,items,sectionName='PYTHON OOP',lead=''){const s=p.slides.add();chrome(s,title,sectionName);if(lead)txt(s,lead,58,112,1150,58,22,false,C.muted);let y=lead?190:132;for(const it of items){txt(s,'•',68,y,28,42,25,true,C.blue);txt(s,it,108,y,1080,58,22,false,C.ink);y+=78;}return s;}
function twoCol(title,leftTitle,left,rightTitle,right,sectionName='PYTHON OOP'){const s=p.slides.add();chrome(s,title,sectionName);txt(s,leftTitle,62,128,530,40,22,true,C.blue);txt(s,rightTitle,688,128,530,40,22,true,C.blue);box(s,62,180,530,430,C.soft,'none','round');box(s,688,180,530,430,C.soft,'none','round');txt(s,left,90,205,474,380,20,false,C.ink,left.includes('def ')||left.includes('class ')?mono:font);txt(s,right,716,205,474,380,20,false,C.ink,right.includes('def ')||right.includes('class ')?mono:font);return s;}
function codeSlide(title,code,notes=[],sectionName='PYTHON OOP'){const s=p.slides.add();chrome(s,title,sectionName);box(s,58,126,760,486,'#F8F9FA',C.line,'round');txt(s,code,86,150,706,438,19,false,C.ink,mono);let y=146;for(const [head,body] of notes){txt(s,head,858,y,330,34,20,true,C.blue);txt(s,body,858,y+38,330,72,18,false,C.ink);y+=132;}return s;}
function checkSlide(title,questions,sectionName){const s=p.slides.add();chrome(s,title,sectionName);let y=140;questions.forEach((q,i)=>{txt(s,String(i+1).padStart(2,'0'),64,y,64,50,20,true,C.blue);txt(s,q,150,y,1040,58,23,false,C.ink);box(s,150,y+66,1040,2,C.line);y+=138;});return s;}

titleSlide('Python 面向对象：\n读懂 AI 训练代码','120 分钟极速课｜3 × 40 分钟');
bullets('今天结束时，你将能读懂这些写法',['model = TinyModel()','output = model.forward(batch)','optimizer.step()','class TinyModel(BaseModel):'],'课程路线','目标不是成为 OOP 专家，而是看懂训练代码的结构。');
bullets('课程分成三个 40 分钟',['第 1 节：类、对象、属性与方法','第 2 节：多个对象如何协作','第 3 节：继承与迷你训练循环'],'课程路线');

section('第 1 节｜对象是什么？','0–40 MIN');
twoCol('我们已经会用字典保存数据','student = {\n  "name": "小林",\n  "score": 86\n}\n\nprint(student["name"])','字典：数据','class Student:\n  def __init__(self, name, score):\n    self.name = name\n    self.score = score\n\nstudent = Student("小林", 86)','类：数据 + 行为','第 1 节');
bullets('类是模板，对象是模板造出的具体实例',['类 Student：规定每个学生对象拥有哪些信息','对象 student：一个具体学生','同一个类可以创建很多互不相同的对象'],'第 1 节');
codeSlide('先看最小的类',`class Student:\n    def __init__(self, name):\n        self.name = name\n\nxiaolin = Student("小林")\nprint(xiaolin.name)`,[['class','定义一个新模板'],['Student(...)','根据模板创建对象'],['.name','读取对象的属性']],'第 1 节');
codeSlide('self 指向“当前这个对象”',`class Student:\n    def __init__(self, name):\n        self.name = name\n\na = Student("小林")\nb = Student("阿杰")\n\nprint(a.name)  # 小林\nprint(b.name)  # 阿杰`,[['self.name','每个对象各自保存一份'],['self','调用方法时由 Python 自动传入']],'第 1 节');
codeSlide('方法：对象能够执行的动作',`class Student:\n    def __init__(self, name, score):\n        self.name = name\n        self.score = score\n\n    def introduce(self):\n        return f"我是{self.name}，得分{self.score}"\n\ns = Student("小林", 86)\nprint(s.introduce())`,[['属性','对象保存的数据'],['方法','定义在类中的函数'],['调用','对象.方法()']],'第 1 节');
checkSlide('第 1 节小测',['Student 是类还是对象？','s = Student("小林", 86) 中，s 是什么？','s.score 和 s.introduce() 有什么区别？'],'第 1 节');

section('第 2 节｜对象如何协作？','40–80 MIN');
bullets('AI 程序像一支分工明确的队伍',['dataset：提供样本','dataloader：组织批次','model：根据输入计算输出','optimizer：更新模型参数'],'第 2 节','每个对象只负责一类工作。');
twoCol('对象可以作为参数传递',`def train_one_step(model, batch):\n    output = model.forward(batch)\n    return output`,'对象也可以成为另一个对象的属性',`class Trainer:\n    def __init__(self, model):\n        self.model = model\n\ntrainer = Trainer(model)`,'第 2 节');
codeSlide('Dataset：把原始列表包装成对象',`class TinyDataset:\n    def __init__(self, samples):\n        self.samples = samples\n\n    def get(self, index):\n        return self.samples[index]\n\ndata = TinyDataset([2, 4, 6])\nprint(data.get(1))  # 4`,[['samples','属性：保存全部样本'],['get','方法：按索引取样本']],'第 2 节');
codeSlide('Model：接收输入并产生输出',`class TinyModel:\n    def __init__(self, weight):\n        self.weight = weight\n\n    def forward(self, x):\n        return x * self.weight\n\nmodel = TinyModel(0.5)\nprint(model.forward(4))  # 2.0`,[['weight','模型对象的参数'],['forward','定义数据怎样向前计算']],'第 2 节');
bullets('读调用链时，只问三个问题',['点号左边是谁？——哪个对象','点号右边是什么？——属性还是方法','括号里传入什么？——数据如何流动'],'第 2 节');
codeSlide('把对象串起来',`dataset = TinyDataset([2, 4, 6])\nmodel = TinyModel(0.5)\n\nx = dataset.get(1)\ny = model.forward(x)\n\nprint(x)  # 4\nprint(y)  # 2.0`,[['第 1 步','dataset 提供 x'],['第 2 步','model 把 x 变成 y']],'第 2 节');
checkSlide('第 2 节小测',['dataset.get(1) 中，哪个是对象？哪个是方法？','model.forward(x) 的输入和输出分别是什么？','为什么不把所有工作都写进一个类？'],'第 2 节');

section('第 3 节｜读懂训练代码','80–120 MIN');
twoCol('继承：在已有模板上继续扩展',`class BaseModel:\n    def train(self):\n        print("进入训练模式")`,'子类获得基类能力',`class TinyModel(BaseModel):\n    def forward(self, x):\n        return x * 0.5\n\nmodel = TinyModel()\nmodel.train()`,'第 3 节');
codeSlide('super() 调用父类的初始化',`class BaseModel:\n    def __init__(self):\n        self.training = True\n\nclass TinyModel(BaseModel):\n    def __init__(self, weight):\n        super().__init__()\n        self.weight = weight`,[['super().__init__()','先完成父类要求的初始化'],['self.weight','再添加子类自己的属性']],'第 3 节');
bullets('训练循环中的四个高频动作',['optimizer.zero_grad()：清空上一轮梯度','loss = model.loss(batch)：计算损失','loss.backward()：计算梯度','optimizer.step()：更新参数'],'第 3 节');
codeSlide('迷你训练循环：先看整体',`dataset = TinyDataset([2, 4, 6])\nmodel = TinyModel(0.5)\noptimizer = TinyOptimizer(model)\n\nfor i in range(3):\n    batch = dataset.get(i)\n    output = model.forward(batch)\n    loss = model.loss(output, batch)\n    optimizer.step(loss)`,[['创建对象','dataset / model / optimizer'],['循环','重复读取、计算、更新'],['数据流','batch → output → loss']],'第 3 节');
codeSlide('逐行追踪一次训练',`batch = dataset.get(i)\n# 取出一批数据\n\noutput = model.forward(batch)\n# 模型计算预测\n\nloss = model.loss(output, batch)\n# 比较预测与目标\n\noptimizer.step(loss)\n# 根据损失更新模型`,[['读法','先找点号左侧对象'],['再看','方法名表达的动作'],['最后','追踪返回值去了哪里']],'第 3 节');
checkSlide('最终挑战：请标出五类元素',['哪些行定义了类？','哪些变量保存对象？','哪些是属性访问？哪些是方法调用？','TinyModel 继承了哪个类？'],'第 3 节');
bullets('遇到真实 AI 代码，按这个顺序读',['先圈出 class：有哪些角色','再圈出 = Class(...)：创建了哪些对象','再追踪 对象.方法(...)：谁让谁做了什么','最后看循环：这些动作按什么顺序重复'],'课程总结');
titleSlide('你不必一次读懂全部细节','先看懂对象的角色与调用顺序，再深入张量、梯度和框架 API。','下一步');

for(const [i,s] of p.slides.items.entries()){const b=await p.export({slide:s,format:'png',scale:1});await fs.writeFile(`${QA}/slide-${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await b.arrayBuffer()));const l=await s.export({format:'layout'});await fs.writeFile(`${QA}/slide-${String(i+1).padStart(2,'0')}.json`,await l.text());}
const pptx=await PresentationFile.exportPptx(p);await pptx.save(OUT);console.log(OUT,p.slides.items.length);
