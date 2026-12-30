"""Create public-facing PDFs from the verified portfolio narrative.
No original data is read. The only numerical evaluation results are explicitly
labelled synthetic, copied from the supplied public-version analysis report.

Python 3.10+, pip install pymupdf==2.3 fonttools==4.69.1
On Windows use installed NotoSansKR-VF.ttf, or set PORTFOLIO_FONT_DIR to a folder containing NotoSansCJK-Regular.ttc and
NotoSansCJK-Bold.ttc (the KR face is index 1), or edit font_path() to use KR OTFs.
Usage: python build_portfolio_pdfs.py --out deliverables
"""
from pathlib import Path
import argparse, math, os, tempfile
import pymupdf as fitz
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.ttLib import TTFont
from fontTools import subset

INK="#18253A"; DARK="#101C30"; BLUE="#214BE5"; MID="#45607F"; MUTED="#56677B"
PAPER="#FAFBFE"; WHITE="#FFFFFF"; PALE="#EDF2FF"; RULE="#D7DFE8"; LIGHT="#AFC1EA"
AQUA="#79E0CC"; ORANGE="#B85927"; GOLD="#F5C17C"; LGRAY="#F0F3F7"
FACES={}; FONTS={}
S=.75

def c(h):
    h=h.lstrip("#"); return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))

def font_path(weight):
    directory=Path(os.environ.get("PORTFOLIO_FONT_DIR","/usr/share/fonts/opentype/noto"))
    for name in (f"NotoSansCJK-{weight}.ttc",f"NotoSansCJKkr-{weight}.otf"):
        p=directory/name
        if p.exists(): return p
    windows = Path(os.environ.get("WINDIR", "/nonexistent")) / "Fonts" / "NotoSansKR-VF.ttf"
    if windows.exists():
        return windows
    raise FileNotFoundError(f"Set PORTFOLIO_FONT_DIR to Noto Sans CJK KR fonts: {directory}")

def prepare_fonts(tmp):
    source=Path(__file__).read_text(encoding="utf-8") + "".join(chr(i) for i in range(32,127))+"≤≥−×Δ·•→←"
    for k,w in [("R","Regular"),("B","Bold")]:
        p=font_path(w); f=TTFont(str(p),fontNumber=1 if p.suffix==".ttc" else -1)
        if "fvar" in f:
            instantiateVariableFont(f, {"wght": 700 if k == "B" else 400}, inplace=True)
        sub=subset.Subsetter(options=subset.Options(retain_gids=True))
        sub.populate(text=source); sub.subset(f)
        dest=Path(tmp)/(w + (".ttf" if p.suffix == ".ttf" else ".otf")); f.save(dest)
        FACES[k]=str(dest); FONTS[k]=fitz.Font(fontfile=str(dest))

class P:
    def __init__(self,doc,w,h,bg=WHITE):
        self.w=w; self.h=h; self.p=doc.new_page(width=w*S,height=h*S)
        for k in FACES: self.p.insert_font(fontname="NS"+k,fontfile=FACES[k])
        self.rect(0,0,w,h,bg)
    def r(self,x,y,w,h): return fitz.Rect(x*S,y*S,(x+w)*S,(y+h)*S)
    def pt(self,x,y): return fitz.Point(x*S,y*S)
    def rect(self,x,y,w,h,fill=None,stroke=None,sw=1):
        self.p.draw_rect(self.r(x,y,w,h), color=c(stroke) if stroke else None,fill=c(fill) if fill else None,width=sw*S)
    def line(self,x1,y1,x2,y2,color=RULE,sw=1,dash=None):
        self.p.draw_line(self.pt(x1,y1),self.pt(x2,y2),color=c(color),width=sw*S,dashes=dash)
    def dot(self,x,y,r=4,fill=BLUE):
        self.p.draw_circle(self.pt(x,y),r*S,color=None,fill=c(fill))
    def arrow(self,x1,y,x2,color=BLUE,sw=2):
        self.line(x1,y,x2,y,color,sw)
        self.line(x2-8,y-5,x2,y,color,sw); self.line(x2-8,y+5,x2,y,color,sw)
    def measure(self,t,size,bold=False): return FONTS["B" if bold else "R"].text_length(t,fontsize=size)
    def wrap(self,t,size,width,bold):
        lines=[]
        for para in t.split("\n"):
            if not width or self.measure(para,size,bold)<=width:
                lines.append(para); continue
            words=para.split(" "); cur=""
            for word in words:
                cand=(cur+" "+word).strip()
                if self.measure(cand,size,bold)>width and cur:
                    lines.append(cur);cur=word
                else: cur=cand
                while self.measure(cur,size,bold)>width:
                    i=1
                    while i<len(cur) and self.measure(cur[:i+1],size,bold)<=width:i+=1
                    lines.append(cur[:i]);cur=cur[i:]
            lines.append(cur)
        return lines
    def text(self,x,y,t,size=22,color=INK,bold=False,width=None,lead=None,align="left"):
        lead=lead or size*1.48
        lines=self.wrap(t,size,width,bold)
        for i,line in enumerate(lines):
            tw=self.measure(line,size,bold)
            xx=x if align=="left" else x+(width-tw)/2 if align=="center" else x+width-tw
            yy=y+i*lead+size*1.03
            if xx<-0.1 or xx+tw>self.w+0.1 or yy+size*.30>self.h+.1:
                raise ValueError(f"Bounds: {line!r} ({xx},{yy}) {tw}, page {self.w}x{self.h}")
            self.p.insert_text(self.pt(xx,yy),line,fontname="NS"+("B" if bold else "R"),fontsize=size*S,color=c(color))
        return y+len(lines)*lead
    def head(self,title,subtitle=None):
        self.text(64,46,title,39,bold=True,width=1152,lead=49)
        if subtitle: self.text(66,108,subtitle,22,MUTED,width=1150,lead=30)
    def foot(self,n,total,dark=False,note=None):
        col=LIGHT if dark else MUTED
        if note:self.text(65,638,note,14,col,width=1070,lead=21)
        self.line(64,675,1216,675,"#46536C" if dark else RULE)
        self.text(64,686,"방세민  /  공유오피스 무료체험 프로모션",13,col)
        self.text(1130,686,f"{n:02d} / {total:02d}",13,col,width=86,align="right")
    def rh(self,title,n,sub=None):
        self.text(55,40,"BANG SEMIN  /  DATA ANALYTICS PORTFOLIO",13,BLUE,True)
        self.text(55,76,title,36,bold=True,width=684,lead=46)
        if sub:self.text(57,131,sub,15,MUTED,width=680,lead=22)
        self.line(55,166,739,166,RULE)
        self.rf(n)
    def rf(self,n):
        self.line(55,1053,739,1053,RULE)
        self.text(55,1065,"공유오피스 고객 행동 분석 및 프로모션 의사결정 최적화",12,MUTED,width=600)
        self.text(683,1065,f"{n:02d} / 06",12,MUTED,width=56,align="right")
    def section(self,x,y,title,width=684):
        self.text(x,y,title,19,BLUE,True,width=width)
    def para(self,x,y,t,width=684,size=17,color=INK):
        return self.text(x,y,t,size,color,width=width,lead=size*1.60)
    def bar(self,x,y,w,h,color=BLUE): self.rect(x,y,w,h,color)

def timeline(p,x,y,w,kind="day",compact=False):
    # Explicitly conceptual, with no measured times or inferred session gap threshold.
    if kind=="day":
        p.line(x,y+30,x+w,y+30,RULE,2)
        p.rect(x+25,y+17,w*.25,26,BLUE)
        p.rect(x+w*.63,y+17,w*.27,26,BLUE)
        p.text(x+25,y-9,"오전 이용",15,BLUE,True)
        p.text(x+w*.46,y+49,"외출 공백",14,MUTED,width=w*.19,align="center")
        p.text(x+w*.63,y-9,"오후 재입실",15,BLUE,True)
    else:
        p.line(x,y+30,x+w,y+30,RULE,2)
        p.rect(x+w*.18,y+17,w*.66,26,BLUE)
        p.line(x+w*.50,y-5,x+w*.50,y+55,MID,1.5,dash="[3 3] 0")
        p.text(x+w*.50-42,y-29,"자정 경계",15,MUTED,width=84,align="center")
        p.text(x+w*.18,y+49,"밤 입실",15,BLUE,True)
        p.text(x+w*.69,y+49,"퇴실",15,BLUE,True)

def presentation(out):
    d=fitz.open();T=9
    # 1: editorial cover; graphic is schematic texture, not a chart.
    p=P(d,1280,720,DARK)
    p.rect(902,0,378,720,"#152A53")
    p.rect(902,0,8,720,BLUE)
    p.text(72,64,"DATA ANALYTICS  /  CASE STUDY",20,AQUA,True)
    p.text(70,151,"공유오피스\n고객 행동 분석",62,WHITE,True,width=815,lead=82)
    p.text(74,332,"프로모션 의사결정 최적화",45,WHITE,True)
    p.text(76,432,"고객 행동 군집화와 운영 의사결정",26,LIGHT,width=760)
    p.line(76,553,830,553,"#455370")
    p.text(76,577,"방세민",26,WHITE,True)
    p.text(76,620,"데이터 분석 부트캠프  /  팀 프로젝트",20,LIGHT)
    # Concept artwork: abstract access patterns, no scale or observations.
    for idx,(sx,ln) in enumerate([(28,134),(101,170),(46,230),(69,116),(143,158),(39,190)]):
        yy=137+idx*69
        p.rect(943,yy,296,2,"#355080")
        p.rect(943+sx,yy-10,ln,22,["#688BF9","#B9CCFF","#78DCCB"][idx%3])
    p.text(947,587,"CUSTOMER\nBEHAVIOR",30,WHITE,True,lead=37)

    # 2: opening decision and role
    p=P(d,1280,720);p.head("무료체험 고객을 어떻게 관리할 것인가","고객 행동을 해석하고, 필요한 안내와 선별 기준을 제안하는 프로젝트")
    p.rect(64,168,636,330,DARK)
    p.text(92,190,"핵심 결과",17,AQUA,True)
    p.text(92,228,"4가지 행동 유형",43,WHITE,True)
    p.text(95,294,"단회와 반복 이용을 분리해 조건부 군집을 설계",21,LIGHT,width=575)
    p.line(92,352,670,352,"#455370")
    p.text(92,374,"기존 선별 규칙 유지",33,WHITE,True)
    p.text(94,424,"팀 비교에서 동일 선별 규모의 모델 우위가 없었음",20,LIGHT,width=580)
    p.text(745,185,"개인 기여",23,BLUE,True)
    p.text(745,226,"행동 피처 설계\n관측 단위별 군집 비교\n조건부 모델 설계 및 최종안 제안",23,INK,width=470,lead=46)
    p.line(746,381,1210,381,RULE)
    p.text(745,398,"팀 공동 작업",23,BLUE,True)
    p.text(745,439,"세션 정의와 예측 비교,\n운영 전략 및 경제성 검토",22,INK,width=470,lead=34)
    p.text(67,537,"데이터 공개 범위",17,BLUE,True)
    p.text(67,569,"부트캠프에서 제공한 실제 기업의 마스킹된 데이터로 분석했습니다. 원본, 기업 식별 정보 및 내부 수치는 공개하지 않습니다.",18,MUTED,width=1140,lead=26)
    p.foot(2,T,note="실제 안내 발송이나 개입 효과 측정은 진행하지 않았습니다.")

    # 3: timeline
    p=P(d,1280,720);p.head("방문일만으로는 이용 행동을 설명하기 어렵다","날짜와 이용 구간을 구분하기 위해 팀은 출입 기록 기반의 세션 정의를 검토")
    for y,title,kind,decision in [(184,"같은 날 여러 번 이용","day","방문일은 하루지만 이용 구간은 여럿"),(377,"자정을 넘긴 연속 이용","night","날짜가 바뀌어도 연속 이용일 수 있음")]:
        p.text(67,y,title,26,bold=True)
        timeline(p,70,y+83,668,kind)
        p.rect(792,y+4,424,145,PALE)
        p.text(814,y+25,"관측 단위의 차이",17,BLUE,True)
        p.text(814,y+59,decision,24,INK,True,width=373,lead=34)
    p.line(66,354,1215,354,RULE)
    p.text(67,592,"세션 구성: 입·퇴실 연결, 누락·중복 점검, 외출 공백 검토, 재실시간 산출",22,bold=True,width=1150)
    p.foot(3,T,note="가상 이용 사례입니다. 실제 세션 분리는 검토한 공백 기준에 따라 달라집니다.")

    # 4: feature design
    p=P(d,1280,720);p.head("단회와 반복 이용에서 변동폭의 의미가 다르다","단회 고객의 변동폭은 정의할 수 없으므로, 반복 고객의 변동폭 0과 구분")
    p.text(68,181,"단회 이용 고객",26,bold=True)
    p.text(663,181,"반복 이용 고객",26,bold=True)
    p.line(640,177,640,532,RULE)
    for cx,repeat in [(68,False),(663,True)]:
        p.text(cx,228,"세션 재실시간  /  개념 예시",17,MUTED)
        lengths=[246] if not repeat else [246,246,246]
        for j,l in enumerate(lengths):
            p.text(cx,272+j*43,f"세션 {j+1}",17,MUTED)
            p.rect(cx+100,279+j*43,l,20,BLUE)
        p.line(cx,408,cx+526,408,RULE)
        p.text(cx,429,"평균 재실시간",19,MUTED)
        p.text(cx+257,424,"사용",25,BLUE,True)
        p.text(cx,474,"최장 - 최단 재실시간",19,MUTED)
        p.text(cx+257,469,"정의 불가" if not repeat else "0 (동일 길이)",24,BLUE,True)
    p.rect(64,555,1152,66,DARK)
    p.text(84,570,"설계 판단: 세션 수로 먼저 분기하고, 각 그룹에서 의미 있는 피처만 사용",24,WHITE,True,width=1112)
    p.foot(4,T,note="도형 길이는 설명용입니다. 실제 분포나 내부 임계값을 나타내지 않습니다.")

    # 5: Architecture, not cards
    p=P(d,1280,720);p.head("조건부 GMM으로 네 가지 유형을 설계","개인 담당: 행동 피처 구성, 알고리즘 및 군집 수 비교, 최종 모델 제안")
    p.text(66,185,"고객별 세션 수",22,BLUE,True)
    p.rect(65,256,180,130,DARK)
    p.text(85,282,"분기",29,WHITE,True)
    p.text(85,328,"단회 / 반복",20,LIGHT)
    p.line(245,321,295,321,BLUE,2); p.line(295,241,295,466,BLUE,2)
    for y,lab,features,scale,cov,outputs in [
        (204,"단회 이용","평균 재실시간","StandardScaler","full GMM · 2성분",("단회 단시간","단회 장시간")),
        (429,"반복 이용","평균 + 변동폭","RobustScaler","tied GMM · 2성분",("반복 단시간","반복 장시간"))]:
        p.arrow(295,y+37,326)
        p.text(335,y-30,lab,19,BLUE,True)
        p.rect(328,y,231,78,PALE)
        p.text(343,y+13,features,22,bold=True,width=204,lead=30)
        p.text(344,y+46,"log1p 변환",16,MUTED)
        p.arrow(559,y+39,595)
        p.rect(600,y,248,78,LGRAY)
        p.text(615,y+10,scale,19,bold=True,width=220)
        p.text(615,y+42,cov,17,MUTED,width=220)
        p.line(848,y+39,870,y+39,BLUE,2)
        p.line(870,y+9,870,y+69,BLUE,2)
        p.arrow(870,y+9,884); p.arrow(870,y+69,884)
        p.rect(888,y-16,326,50,BLUE)
        p.text(905,y-5,outputs[0],22,WHITE,True)
        p.rect(888,y+44,326,50,PALE)
        p.text(905,y+55,outputs[1],22,INK,True)
    p.text(66,580,"기록 부족 고객은 미배정으로 유지하고, 경계 사례는 추가 확인 대상으로 분리",22,bold=True,width=1145)
    p.foot(5,T,note="각 분기의 두 성분을 평균 재실시간 순서로 해석했습니다. 공분산 구조별 우위를 별도로 주장하지 않습니다.")

    # 6: decision evidence
    p=P(d,1280,720);p.head("군집의 분리도뿐 아니라 활용 가능성을 검토","K-means, GMM, K-medoids를 비교하고 관측 단위와 피처 구성을 바꾸며 후보를 좁힘")
    p.text(66,176,"선택 과정",20,BLUE,True)
    for j,(a,b) in enumerate([("관측 단위","방문일 / 세션"),("알고리즘","K-means / GMM / K-medoids"),("피처","평균 / 변동폭 / 확장 피처")]):
        y=221+j*97
        p.text(66,y,a,19,MUTED,True)
        p.text(66,y+31,b,25,bold=True,width=515)
        p.line(66,y+77,565,y+77,RULE)
    p.rect(602,175,613,389,DARK)
    p.text(628,198,"조건부 GMM을 제안한 근거",26,WHITE,True)
    for j,(a,b) in enumerate([("분리도","더 높게 분리되는 대안도 존재"),("행동 해석","반복 단시간 이용을 독립적으로 설명"),("안정성","재표집과 후향 재학습으로 배정 검토")]):
        y=259+j*89
        p.text(628,y,a,19,AQUA,True)
        p.text(628,y+29,b,23,WHITE,width=559)
        if j<2:p.line(628,y+69,1189,y+69,"#41516B")
    p.text(66,585,"팀 채택: 운영에 설명할 수 있는 네 가지 행동 유형",26,BLUE,True)
    p.foot(6,T,note="실제 프로젝트의 선택 논리입니다. 기업 내부 지표는 비공개이며, 전체 원시 파이프라인 재현은 미확인입니다.")

    # 7: matrix customer hypotheses
    p=P(d,1280,720);p.head("행동 유형에 따라 후속 안내를 다르게 설계","체험 종료 후 전체 관측 기록으로 유형을 해석하고, 유형별 메시지 가설을 제안")
    p.text(227,178,"단시간 이용",23,BLUE,True)
    p.text(729,178,"장시간 이용",23,BLUE,True)
    p.text(68,280,"단회\n이용",25,bold=True,lead=34)
    p.text(68,467,"반복\n이용",25,bold=True,lead=34)
    for col,row,title,question in [
        (0,0,"단회 단시간","이용 중 불편이 있었는가?"),
        (1,0,"단회 장시간","추가 이용이 필요한가?"),
        (0,1,"반복 단시간","짧게 이용하는 방식에 맞는 안내는?"),
        (1,1,"반복 장시간","정기 이용 안내가 필요한가?")]:
        x=220+col*500;y=218+row*187
        p.rect(x,y,480,169,PALE if row==0 else LGRAY)
        p.rect(x,y,5,169,BLUE)
        p.text(x+24,y+20,title,29,bold=True)
        p.text(x+24,y+74,question,24,INK,width=428,lead=34)

    p.foot(7,T,note="유형별 메시지의 효과는 검증되지 않았습니다. 유형명은 관측된 이용 행동을 설명하기 위한 해석입니다.")

    # 8: decision + operational sequence
    p=P(d,1280,720);p.head("운영 기준은 기존 규칙을 유지하기로 했다","팀의 사후 평가: 다음 날 새 이용 세션이 기록되지 않은 고객을 같은 선별 규모로 비교")
    p.rect(64,172,500,226,DARK)
    p.text(89,194,"같은 인원을 선별한 결과",20,AQUA,True)
    p.text(89,240,"기존 규칙 유지",42,WHITE,True)
    p.text(92,308,"모델이 더 많은 위험 사례를\n포착하지 못함",21,LIGHT,lead=31)
    p.text(611,183,"비교 기준",22,BLUE,True)
    p.text(611,223,"전체 순위 성능",23,bold=True)
    p.text(611,255,"예측 모델의 순위 성능이 좋아도",21,MUTED)
    p.text(611,309,"동일 일별 선별 규모",23,bold=True)
    p.text(611,341,"실제 연락 가능한 인원에서의 포착 수가 중요",21,MUTED,width=600)
    p.line(64,426,1216,426,RULE)
    p.text(65,444,"시점별 운영 제안",19,BLUE,True)
    for j,(a,b) in enumerate([("첫 방문 전","이용 시작 지원"),("첫 방문 후","초기 위험 선별"),("체험 종료 후","행동 유형별 안내 검토")]):
        x=66+j*385
        p.dot(x+5,503,5,BLUE)
        if j<2:p.line(x+10,503,x+384,503,RULE,2)
        p.text(x,523,a,24,bold=True)
        p.text(x,558,b,21,MUTED,width=350)
    p.foot(8,T,note="팀의 운영 제안이며 실제 도입이나 안내에 의한 재방문 증가를 의미하지 않습니다.")

    # 9: close
    p=P(d,1280,720,DARK)
    p.text(65,43,"안내가 효과적인지는 실험으로 검증해야 한다",39,WHITE,True,width=1150)
    p.text(67,106,"후속 검증 제안  /  실제 프로젝트에서는 메시지 발송 실험을 수행하지 않음",22,LIGHT,width=1140)
    p.rect(65,174,542,351,"#192C4D")
    p.text(87,197,"무작위 A/B 테스트",25,AQUA,True)
    p.text(87,249,"안내 대상 고객 무작위 배정",22,WHITE,True)
    p.line(91,296,569,296,"#57739C",2)
    p.text(91,309,"대조군",23,WHITE,True)
    p.text(91,350,"기존 운영",19,LIGHT)
    p.text(349,309,"처치군",23,WHITE,True)
    p.text(349,350,"제안 안내 적용",19,LIGHT)
    p.line(87,395,584,395,"#57739C")
    p.text(87,414,"고정된 관측 창에서 재방문 차이와\n수신 거부, 비용을 함께 측정",22,WHITE,width=490,lead=32)
    p.text(656,193,"남아 있는 한계",25,AQUA,True)
    for j,(a,b) in enumerate([("매출 귀속","결제 시점과 금액 부재"),("재현 범위","세션 이전 전 과정 및 일부 후보 점수 미확인"),("인과효과","관측 위험 점수만으로 개입 효과 판단 불가")]):
        y=245+j*96
        p.text(656,y,a,19,LIGHT,True)
        p.text(656,y+30,b,23,WHITE,width=555,lead=32)
    p.text(66,561,"유형은 안내 내용을 제안하고, 위험은 우선순위를 정한다.",30,WHITE,True,width=1149)
    p.foot(9,T,dark=True,note="실험 이후 증분 효과와 경제성을 검토하고, 충분한 처치 기록 확보 후 업리프트 모델을 평가합니다.")
    d.set_metadata({"title":"공유오피스 고객 행동 분석 및 프로모션 의사결정 최적화","author":"방세민","subject":"Portfolio case presentation"})
    d.save(out,garbage=4,deflate=True);d.close()

def report(out):
    d=fitz.open();W,H=794,1123
    # Page 1: one-page management summary
    p=P(d,W,H)
    p.rect(0,0,W,322,DARK)
    p.text(55,39,"DATA ANALYTICS  /  TECHNICAL CASE REPORT",15,AQUA,True)
    p.text(55,86,"공유오피스 고객 행동 분석\n프로모션 의사결정 최적화",38,WHITE,True,width=684,lead=53)
    p.text(57,218,"방세민   /   고객 군집화 모델 담당",19,LIGHT)
    p.text(57,257,"데이터 분석 부트캠프 팀 프로젝트",16,LIGHT)
    p.rf(1)
    p.text(55,350,"요약",22,BLUE,True)
    p.para(55,389,"무료체험 고객에게 동일한 안내를 제공하면 이용 행동의 차이를 반영하기 어렵습니다. 세션 단위 행동 유형과 초기 미재방문 위험을 바탕으로 후속 안내 및 선별 기준을 제안했습니다.",684,18)
    p.line(55,486,739,486,RULE)
    p.text(55,504,"개인 기여",18,BLUE,True)
    p.text(55,542,"조건부 군집 설계",26,bold=True)
    p.para(55,587,"행동 피처를 설계하고 방문일과 세션 기준을 비교했습니다. 단회·반복 이용의 피처를 분리한 모델을 제안하고 분리도와 안정성을 검토했습니다.",323,16)
    p.line(397,506,397,756,RULE)
    p.text(420,504,"팀의 운영 판단",18,BLUE,True)
    p.text(420,542,"기존 규칙 유지",26,bold=True)
    p.para(420,587,"동일 선별 규모에서는 예측 모델이 기존 규칙보다 더 많은 위험 사례를 포착하지 못했습니다. 네 가지 유형과 기존 규칙을 운영 제안에 연결했습니다.",319,16)
    p.line(55,756,739,756,RULE)
    p.text(55,779,"분석의 범위",19,BLUE,True)
    p.para(55,816,"팀과 함께 세션 정의, 예측 비교, 경제성 및 발표 구성을 검토했습니다. 실제 안내 발송과 효과 측정은 수행하지 않아 결과는 고객 유형 설계와 운영 의사결정 제안에 한정됩니다.",684,16)
    p.rect(55,914,684,110,PALE)
    p.text(72,925,"데이터 보호",16,BLUE,True)
    p.para(72,956,"부트캠프에서 제공한 실제 기업의 마스킹된 데이터로 분석했습니다. 원본·기업 식별 정보·내부 수치는 비공개입니다. 공개 구현과 수치 예시는 독립적으로 생성한 합성 데이터입니다.",650,14)

    # 2 analytic grain
    p=P(d,W,H);p.rh("관측 단위와 피처 설계",2,"출입 기록을 고객 행동으로 해석하기 위한 분석 단위")
    p.section(55,186,"방문일과 세션의 차이")
    p.text(55,224,"같은 날 여러 이용 구간",18,bold=True)
    timeline(p,62,265,420,"day")
    p.text(500,253,"방문일 하루\n이용 구간 여럿",17,BLUE,True,width=228,lead=26)
    p.line(55,346,739,346,RULE)
    p.text(55,365,"자정을 넘긴 연속 이용",18,bold=True)
    timeline(p,62,427,420,"night")
    p.text(500,415,"날짜 둘\n연속 이용 가능",17,BLUE,True,width=228,lead=26)
    p.para(55,510,"팀은 입·퇴실 연결, 누락과 중복, 외출 공백 및 자정 경계를 검토해 세션별 재실시간을 산출했습니다. 도식은 설명용이며, 실제 세션 분리는 공백 기준에 달려 있습니다.",684,16,MUTED)
    p.line(55,602,739,602,RULE)
    p.section(55,620,"피처의 정의")
    # table
    p.rect(55,659,684,38,DARK)
    for x,t in [(66,"행동 피처"),(307,"단회"),(500,"반복")]:p.text(x,668,t,15,WHITE,True)
    for i,(t,a,b) in enumerate([("평균 재실시간","사용","사용"),("변동폭 = 최장 - 최단","정의 불가","사용 (0 가능)"),("세션 수","분기 기준","분기 기준")]):
        y=697+i*54
        p.rect(55,y,684,54,PALE if i%2==0 else WHITE)
        p.text(67,y+13,t,17,bold=True,width=229)
        p.text(307,y+13,a,16,INK,width=190)
        p.text(500,y+13,b,16,INK,width=220)
        p.line(55,y+54,739,y+54,RULE)
    p.text(55,879,"설계 판단",18,BLUE,True)
    p.para(55,913,"단회의 구조적 결측을 0으로 대체하면 세션 길이가 일정한 반복 고객과 구별하기 어렵습니다. 세션 수로 먼저 분리하고 각 분기에 적절한 피처를 사용했습니다. 기록이 부족한 고객은 강제 분류하지 않았습니다.",684,16)

    # 3 model selection
    p=P(d,W,H);p.rh("후보 비교와 모델 선택",3,"분리도와 고객 행동의 해석 가능성을 함께 검토")
    p.section(55,186,"실험 설계")
    rows=[
      ("관측 단위","방문일 기준 군집에서 세션 기준으로 확장"),
      ("알고리즘","K-means, GMM, K-medoids 및 조건부 모델 비교"),
      ("변환·군집 수","log1p, 스케일링, 군집 수와 피처 구성을 검토"),
      ("피처 확장","이용 집중도·첫 이용 시점은 분리도를 낮춤. 달력 피처는 표본과 안정성 제약으로 유형 해석에 활용")]
    yy=222
    for lab,desc in rows:
        p.text(56,yy,lab,17,BLUE,True,width=140)
        p.text(205,yy,desc,16,width=532,lead=24)
        p.line(55,yy+53,739,yy+53,RULE);yy+=64
    p.section(55,494,"최종 모델 구성")
    p.rect(55,532,684,40,DARK)
    p.text(66,542,"분기",15,WHITE,True)
    p.text(187,542,"단회 이용",15,WHITE,True)
    p.text(452,542,"반복 이용",15,WHITE,True)
    for i,(label,a,b) in enumerate([("피처","평균 재실시간","평균 + 변동폭"),("변환","log1p","log1p"),("스케일링","StandardScaler","RobustScaler"),("모델","GMM 2성분 / full","GMM 2성분 / tied")]):
        y=572+i*45
        p.rect(55,y,684,45,PALE if i%2==0 else WHITE)
        p.text(66,y+10,label,15,bold=True,width=120)
        p.text(187,y+10,a,15,width=255)
        p.text(452,y+10,b,15,width=275)
        p.line(55,y+45,739,y+45,RULE)
    p.rect(55,780,684,225,DARK)
    p.text(73,797,"왜 조건부 GMM인가",21,AQUA,True)
    p.para(73,842,"분리도가 더 높은 대안도 있었지만, 반복 단시간 이용을 따로 설명하고 재표집에서의 안정성도 검토한 조건부 모델을 제안했습니다. 팀은 네 가지 행동 유형을 채택했습니다.",648,16,WHITE)
    p.text(73,905,"안내 가설  /  단회 단시간: 불편 확인, 단회 장시간: 추가 이용 필요 확인",14,LIGHT,width=648)
    p.text(73,929,"반복 단시간: 짧은 이용 안내, 반복 장시간: 정기 이용 안내",14,LIGHT,width=648)
    p.text(73,958,"성분 해석은 평균 재실시간 순서. 공분산 구조별 우위는 확인하지 못했습니다.",14,LIGHT,width=648)

    # 4 evaluation
    p=P(d,W,H);p.rh("시간 분리와 재현 검토",4,"모델 선택과 후향 적용의 역할을 구분")
    p.section(55,186,"검증 흐름")
    for i,(lab,desc) in enumerate([("학습 구간","전처리기 적합\n모델 학습"),("검증 구간","후보 비교\n모델 선택"),("후향 적용","분포 변화와\n배정 일치 검토")]):
        x=55+i*233
        p.rect(x,228,216,132,DARK if i==0 else PALE)
        p.text(x+14,242,lab,20,WHITE if i==0 else BLUE,True)
        p.text(x+14,280,desc,16,LIGHT if i==0 else INK,width=187,lead=25)
        if i<2:p.arrow(x+217,294,x+231,BLUE,1.5)
    p.para(55,382,"학습 구간에만 전처리기를 적합했습니다. 검증 구간은 후보 선택에 사용했으며 이후 구간은 후향적으로 검토했습니다. 따라서 완전히 독립적인 미래 성능 검증으로 해석할 수 없습니다.",684,16)
    p.section(55,482,"평가 지표의 목적")
    for i,(a,b) in enumerate([("Silhouette","군집 내부 응집과 다른 군집과의 분리"),("Calinski-Harabasz","군집 간 분산과 군집 내부 분산의 비율"),("ARI","재표집 후 군집 배정의 일치 정도"),("PSI","기준 구간 대비 피처 분포 변화")]):
        y=519+i*58
        p.text(55,y,a,17,BLUE,True,width=235)
        p.text(300,y,b,17,width=439,lead=25)
        p.line(55,y+45,739,y+45,RULE)
    p.rect(55,767,684,235,PALE)
    p.text(73,782,"확인한 범위와 남은 과제",21,BLUE,True)
    p.text(73,825,"확인",16,BLUE,True)
    p.para(155,822,"저장된 세션에서 재학습한 군집 배정이 기준 라벨과 일치했습니다. 낮은 소속 확률은 경계 검토 신호로 해석했습니다.",566,16)
    p.line(73,897,721,897,RULE)
    p.text(73,914,"미확인",16,ORANGE,True)
    p.para(155,911,"원시 출입 기록부터의 독립 재현과 일부 탐색 모델의 저장 점수는 확인하지 못했습니다. 라벨 일치 자체는 정답률이나 미래 성능을 뜻하지 않습니다.",566,16)

    # 5 synthetic separate, direct labeled bars
    p=P(d,W,H);p.rh("공개 구현의 합성 검증",5,"실제 기업 데이터나 실제 프로젝트 성능이 아닌 별도 합성 예제")
    p.rect(55,186,684,76,PALE)
    p.text(72,195,"합성 데이터 결과",18,BLUE,True)
    p.text(72,226,"원본 성능을 대체하지 않으며 실제 모델 채택의 근거로 사용하지 않습니다.",15,MUTED,width=650)
    for idx,(title,a,b,caption) in enumerate([
        ("검증 구간 Silhouette",.5726,.4753,"합성 예제에서는 K-means의 분리도가 더 높습니다."),
        ("재표집 평균 ARI",.9946,.8621,"합성 예제에서 K-means의 ARI가 더 높음 (80% 표본, 20회 재표집).")]):
        y=289+idx*246
        p.text(55,y,title,21,bold=True)
        for j,(name,v,color) in enumerate([("K-means",a,MID),("조건부 GMM",b,BLUE)]):
            yp=y+56+j*55
            p.text(55,yp,name,16,INK,width=135)
            p.rect(197,yp+5,438,23,LGRAY)
            p.rect(197,yp+5,438*v,23,color)
            p.text(648,yp-1,f"{v:.4f}",17,INK,True,width=90,align="right")
        p.text(197,y+169,"0",12,MUTED)
        p.text(613,y+169,"1.0",12,MUTED,width=23,align="right")
        p.text(55,y+195,caption,15,MUTED,width=684)
        p.line(55,y+231,739,y+231,RULE)
    p.text(55,786,"0.3275",38,BLUE,True)
    p.text(245,793,"후속 합성 구간 평균 재실시간 PSI",18,bold=True,width=494)
    p.para(245,830,"가상 분포 변화가 있는 예제이며 유형 해석을 재검토할 필요가 있음을 보여줍니다.",494,15)
    p.line(55,892,739,892,RULE)
    p.text(55,908,"미배정 19건   /   경계 사례 51건",21,bold=True)
    p.para(55,949,"합성 예제에서 별도 검토 대상으로 유지한 건수입니다. 실제 고객 수나 비율을 의미하지 않습니다. 해당 예제는 구현과 검토 절차를 보여주는 용도로만 공개합니다.",684,15,MUTED)

    # 6 business and experiments
    p=P(d,W,H);p.rh("운영 의사결정과 후속 검증",6,"고객 유형과 초기 위험의 역할을 구분하고 실제 효과는 별도로 측정")
    p.section(55,186,"시점별 운영안")
    for i,(a,b) in enumerate([("첫 방문 전","이용 시작 지원"),("첫 방문 후","해당 시점까지의 행동으로 위험 선별"),("체험 종료 후","전체 행동 유형으로 안내 가설 검토")]):
        y=220+i*48
        p.text(56,y,a,17,BLUE,True,width=175)
        p.text(239,y,b,17,width=500)
        p.line(55,y+38,739,y+38,RULE)
    p.para(55,374,"팀은 다음 날 새 이용 세션 미기록 고객을 위험 사례로 정의해 사후 평가했습니다. 동일 일별 선별 규모에서 모델이 기존 규칙보다 더 많이 포착하지 못해 기존 규칙을 유지했습니다.",684,16)
    p.section(55,470,"경제성 검토식")
    p.rect(55,508,684,104,DARK)
    p.text(72,523,"기대 순가치 = N × Δp × V - N × c - F",26,WHITE,True,width=650)
    p.text(72,571,"손익분기 증분 확률: Δp ≥ (c + F / N) / V",19,AQUA,True,width=650)
    p.para(55,630,"N: 선별 대상 수, Δp: 안내로 인해 증가한 이용 확률, V: 추가 이용 1건의 가치, c: 1인당 접촉 비용, F: 고정 비용. 비용과 효과를 가정한 검토이며 실제 수익 추정치가 아닙니다. (N, V > 0)",684,15)
    p.section(55,727,"실험 설계 및 한계")
    for y,lab,desc in [
        (764,"무작위 배정","대조군과 제안 안내군을 무작위 배정. 배정 이후 관측 창을 고정하고 발송 실패도 최초 배정군에 포함."),
        (846,"측정 지표","재방문 차이와 수신 거부, 접촉 비용을 측정. 결제 시점·금액 부재로 체험별 매출 귀속은 현재 불가."),
        (928,"고도화","충분한 처치 기록 확보 후 업리프트 검증. 관측 위험 점수는 실제 안내의 증분 효과를 입증하지 않음.")]:
        p.text(55,y,lab,16,BLUE,True,width=142)
        p.para(204,y-2,desc,535,15)
        if y<928:p.line(55,y+67,739,y+67,RULE)
    d.set_metadata({"title":"공유오피스 고객 행동 분석 및 프로모션 의사결정 최적화 - 기술 보고서","author":"방세민","subject":"Portfolio technical case report"})
    d.save(out,garbage=4,deflate=True);d.close()

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",default="deliverables");args=ap.parse_args()
    dest=Path(args.out);dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        prepare_fonts(tmp)
        presentation(dest/"presentation.pdf")
        report(dest/"analysis-report.pdf")
    print("PDFs created:",dest.resolve())

if __name__=="__main__": main()
