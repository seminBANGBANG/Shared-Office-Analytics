"""Regenerate the portfolio PDFs using only the independent synthetic example.
Usage (from repository root): python docs/build_pdf.py --out deliverables
Dependencies: existing analysis requirements, PyMuPDF and fonttools.
Set PORTFOLIO_FONT_DIR if Noto Sans CJK KR is not installed.
No original business data is read. Review disclosure authorization before publishing.
"""
from pathlib import Path
import argparse, math, os, tempfile, sys
from threadpoolctl import threadpool_limits
import pymupdf as fitz
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.ttLib import TTFont
from fontTools import subset

INK="#18253A"; DARK="#101C30"; BLUE="#214BE5"; MID="#45607F"; MUTED="#56677B"
PAPER="#FAFBFE"; WHITE="#FFFFFF"; PALE="#EDF2FF"; RULE="#D7DFE8"; LIGHT="#AFC1EA"
TEAL="#087F83"; AQUA="#79E0CC"; ORANGE="#B85927"; GOLD="#F5C17C"; LGRAY="#F0F3F7"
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
    source += Path(__file__).with_name("build_team_pdf.py").read_text(encoding="utf-8")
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
        self.text(683,1065,f"{n:02d} / 07",12,MUTED,width=56,align="right")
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

def load_metrics():
    # Existing public repository layout. No raw data, credentials or external access.
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"analysis"))
    from src.synthetic_data import generate
    from src.features import features, split
    from src.segmentation import fit, predict
    from src.evaluation import evaluate, psi
    import pandas as pd
    with threadpool_limits(limits=1):
        train,valid,later=split(features(*generate()))
        labels=predict(fit(train),later)
        scores=evaluate(train,valid)
        if not scores[["Silhouette","mean ARI"]].apply(lambda col:col.between(0,1)).all().all():
            raise ValueError("Synthetic scores outside the 0–1 chart range; review axis design.")
    active=later["count"]>0
    group=later.loc[active,"count"].map(lambda n:"single" if n==1 else "repeat")
    base=pd.crosstab(labels.loc[active,"baseline"],group).reindex(index=range(4),columns=["single","repeat"],fill_value=0)
    cond=pd.crosstab(labels.loc[active,"type"],group).reindex(index=["S1","S2","R1","R2"],columns=["single","repeat"],fill_value=0)
    assert int(base.to_numpy().sum())==int(cond.to_numpy().sum())==int(active.sum())
    return dict(base=base,cond=cond,scores=scores,psi=psi(train["mean"],later["mean"]),
                assigned=int(active.sum()),unassigned=int((~active).sum()),
                ambiguous=int((labels["review"] & active).sum()),
                mixed_baseline=int((base.gt(0).sum(axis=1)>1).sum()),
                mixed_type=int((cond.gt(0).sum(axis=1)>1).sum()))

def chart_partitions(p,m,x,y,w,h,large):
    # Both panels compare absolute counts on an identical scale.
    leftw=(w-34)/2 if large else w
    labelw=111 if large else 140
    maxn=max(int(m["base"].sum(axis=1).max()),int(m["cond"].sum(axis=1).max()))
    scale=math.ceil(maxn/20)*20
    p.rect(x,y+3,14,14,BLUE);p.text(x+21,y-2,"단회 이용",16,INK)
    p.rect(x+137,y+3,14,14,TEAL);p.text(x+158,y-2,"반복 이용",16,INK)
    p.text(x+w-172,y-2,"합성 사례 수 (건)",15,MUTED,width=172,align="right")
    for i,(title,df,labels) in enumerate([
        ("통합 K-means (4군집)",m["base"],["군집 "+str(k) for k in m["base"].index]),
        ("조건부 GMM (4군집)",m["cond"],["단회 단시간","단회 장시간","반복 단시간","반복 장시간"])]):
        px=x+i*(leftw+34) if large else x
        py=y+48 if large else y+35+i*264
        bw=leftw-labelw-53
        p.text(px,py,title,23 if large else 19,BLUE,True)
        axis=py+52
        for n in [0,scale//2,scale]:
            xp=px+labelw+n/scale*bw
            p.line(xp,axis+22,xp,axis+22+(4*53 if large else 4*43),RULE,1)
            p.text(xp-20,axis-3,str(n),13,MUTED,width=40,align="center")
        for j,(_,row) in enumerate(df.iterrows()):
            yy=axis+26+j*(53 if large else 43)
            p.text(px,yy+2,labels[j],16 if large else 15,INK,width=labelw-9)
            offset=0
            for key,col in [("single",BLUE),("repeat",TEAL)]:
                n=int(row[key]);length=n/scale*bw
                if n:
                    p.rect(px+labelw+offset,yy,length,25,col)
                    if length>23:p.text(px+labelw+offset,yy+2,str(n),14,WHITE,True,width=length,align="center")
                    else:p.text(px+labelw+offset,yy+26,str(n),11,INK,width=max(length,18),align="center")
                offset+=length
            p.text(px+labelw+offset+7,yy+1,str(int(row.sum())),15,INK,True)
        if large and i==0:p.line(x+leftw+17,y+40,x+leftw+17,y+h-6,RULE)
        if not large and i==0:p.line(x,py+257,x+w,py+257,RULE)

def presentation(out,m):
    d=fitz.open();T=10
    # 1: editorial cover; graphic is schematic texture, not a chart.
    p=P(d,1280,720,DARK)
    p.rect(902,0,378,720,"#152A53")
    p.rect(902,0,8,720,BLUE)
    p.text(72,64,"DATA ANALYTICS  /  CASE STUDY",20,AQUA,True)
    p.text(70,151,"공유오피스\n고객 행동 분석",62,WHITE,True,width=815,lead=82)
    p.text(74,332,"프로모션 의사결정 최적화",45,WHITE,True)
    p.text(76,432,"개인 분석  /  고객 행동 군집화와 운영 의사결정",26,LIGHT,width=760)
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
    p.text(92,374,"비교 기준 규칙 유지",33,WHITE,True)
    p.text(94,424,"동일 일별 선별 규모에서 예측 모델 우위 미확인",20,LIGHT,width=580)
    p.text(745,185,"개인 기여",23,BLUE,True)
    p.text(745,226,"행동 피처 설계\n방문일·세션 기준 비교\n조건부 GMM 설계 및 선정 제안",23,INK,width=470,lead=46)
    p.line(746,381,1210,381,RULE)
    p.text(745,398,"팀 공동 작업",23,BLUE,True)
    p.text(745,439,"세션 정의, 위험 예측 비교,\n결과 통합 및 운영 제안",22,INK,width=470,lead=34)
    p.text(67,537,"데이터 공개 범위",17,BLUE,True)
    p.text(67,569,"부트캠프에서 제공한 실제 기업의 마스킹된 데이터로 분석했습니다. 원본, 기업 식별 정보 및 내부 수치는 공개하지 않습니다.",18,MUTED,width=1140,lead=26)
    p.foot(2,T,note="연구상의 비교 규칙이며 실제 기업 정책·안내 효과를 확인한 결과가 아닙니다.")

    # 3: timeline
    p=P(d,1280,720);p.head("방문일만으로는 이용 행동을 설명하기 어렵다","날짜와 이용 구간을 구분하기 위해 팀은 출입 기록 기반의 세션 정의를 검토")
    for y,title,kind,decision in [(184,"같은 날 여러 번 이용","day","방문일은 하루지만 이용 구간은 여럿"),(377,"자정을 넘긴 연속 이용","night","날짜가 바뀌어도 연속 이용일 수 있음")]:
        p.text(67,y,title,26,bold=True)
        timeline(p,70,y+83,668,kind)
        p.rect(792,y+4,424,145,PALE)
        p.text(814,y+25,"관측 단위의 차이",17,BLUE,True)
        p.text(814,y+59,decision,24,INK,True,width=373,lead=34)
    p.line(66,354,1215,354,RULE)
    p.text(67,592,"분석 단위: 체험 신청 회차  /  입·퇴실 기록을 연결해 세션별 재실시간 산출",22,bold=True,width=1150)
    p.foot(3,T,note="가상 이용 사례입니다. 실제 세션 분리는 검토한 공백 기준에 따라 달라집니다.")

    # 4: feature design
    p=P(d,1280,720);p.head("단회와 반복 이용에서 변동폭의 의미가 다르다","단회 이용은 세션 간 비교가 불가하므로, 반복 이용의 변동폭 0과 구분")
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
        p.text(cx+257,469,"비교 불가" if not repeat else "0 (동일 길이)",24,BLUE,True)
    p.rect(64,555,1152,66,DARK)
    p.text(84,570,"설계 판단: 세션 수로 먼저 분기하고, 각 그룹에서 의미 있는 피처만 사용",24,WHITE,True,width=1112)
    p.foot(4,T,note="도형 길이는 설명용입니다. 실제 분포나 내부 임계값을 나타내지 않습니다.")

    # 5: Architecture, not cards
    p=P(d,1280,720);p.head("조건부 GMM으로 네 가지 유형을 설계","개인 담당: 행동 피처 구성, 알고리즘 및 군집 수 비교, 최종 모델 제안")
    p.text(66,185,"신청 회차별 세션 수",22,BLUE,True)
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

    # 6: candidate decision, qualitative historical evidence only.
    p=P(d,1280,720);p.head("분리도와 안정성을 검토한 뒤 행동 유형을 선택했다","개인 담당: 관측 단위, 피처, 알고리즘 비교로 후보를 좁히고 최종 선택 기준을 제안")
    p.text(66,169,"후보 설계",20,BLUE,True)
    p.text(423,169,"비교 과정에서 확인한 특성",20,BLUE,True)
    p.text(1031,169,"판단",20,BLUE,True)
    for j,(a,b,c1) in enumerate([
        ("통합 3군집","간결하고 안정적인 대안 · 반복 단시간 분리 부족","대안"),
        ("조건부 4군집","단회·반복을 먼저 구분 · 반복 단시간 독립 해석","채택"),
        ("통합 5군집","분리도 우수 · 일부 재표집에서 배정 불안정","보류")]):
        y=210+j*92
        p.rect(64,y,1152,80,PALE if j==1 else PAPER)
        if j==1:p.rect(64,y,5,80,BLUE)
        p.text(85,y+19,a,25,bold=True,width=320)
        p.text(423,y+22,b,20,INK,width=590,lead=27)
        p.text(1031,y+20,c1,23,BLUE if j==1 else MUTED,True)
    p.line(64,495,1216,495,RULE)
    p.text(66,520,"선정 기준",21,BLUE,True)
    p.text(66,558,"반복 단시간 이용을 별도 유형으로 설명하면서",28,bold=True,width=1150)
    p.text(66,595,"각 유형의 안내 가설을 연결할 수 있는가?",28,bold=True,width=1150)
    p.foot(6,T,note="실제 프로젝트의 정성적 선택 근거입니다. 내부 성능 지표와 원본 데이터는 공개하지 않습니다.")

    # 7: independently generated illustration of structural differences.
    p=P(d,1280,720); p.head("합성 예제에서 두 모델의 유형 구분을 비교했다","실제 후보 비교와 별개로 생성한 합성 사례를 비교 · 실제 기업 데이터나 실제 성능이 아님")
    chart_partitions(p,m,64,176,1152,402,large=True)
    p.text(66,589,f"통합 모델: 혼합 군집 {m['mixed_baseline']}개   /   조건부 모델: 혼합 군집 {m['mixed_type']}개 (분기 구조상)",24,BLUE,True,width=1145)
    p.foot(7,T,note=f"합성 후속 사례 {m['assigned']}건만 표시. 미배정 {m['unassigned']}건 제외. 유형 분리는 구조적 제약이며 정답률·성능 우위를 뜻하지 않습니다.")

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
        (1,1,"반복 장시간","정기 이용 안내가 도움이 될까?")]:
        x=220+col*500;y=218+row*187
        p.rect(x,y,480,169,PALE if row==0 else LGRAY)
        p.rect(x,y,5,169,BLUE)
        p.text(x+24,y+20,title,29,bold=True)
        p.text(x+24,y+74,question,24,INK,width=428,lead=34)

    p.foot(8,T,note="유형별 메시지의 효과는 검증되지 않았습니다. 유형명은 관측된 이용 행동을 설명하기 위한 해석입니다.")

    # 8: decision + operational sequence
    p=P(d,1280,720);p.head("팀은 연구상의 비교 규칙 유지를 제안했다","팀의 사후 평가: 다음 날 새 이용 세션이 미기록된 사례를 동일 일별 선별 규모로 비교")
    p.rect(64,172,500,226,DARK)
    p.text(89,194,"동일 선별 규모의 비교",20,AQUA,True)
    p.text(89,240,"비교 규칙 유지",42,WHITE,True)
    p.text(92,308,"모델이 더 많은 위험 사례를\n포착하지 못함",21,LIGHT,lead=31)
    p.text(611,183,"비교 기준",22,BLUE,True)
    p.text(611,223,"전체 순위 성능",23,bold=True)
    p.text(611,255,"예측 모델의 순위 성능이 좋아도",21,MUTED)
    p.text(611,309,"동일 일별 선별 규모",23,bold=True)
    p.text(611,341,"같은 연락 가능 규모에서의 위험 사례 포착 수가 중요",21,MUTED,width=600)
    p.line(64,426,1216,426,RULE)
    p.text(65,444,"시점별 운영 제안",19,BLUE,True)
    for j,(a,b) in enumerate([("첫 방문 전","이용 시작 지원"),("첫 방문 후","초기 위험 선별"),("체험 종료 후","행동 유형별 안내 검토")]):
        x=66+j*385
        p.dot(x+5,503,5,BLUE)
        if j<2:p.line(x+10,503,x+384,503,RULE,2)
        p.text(x,523,a,24,bold=True)
        p.text(x,558,b,21,MUTED,width=350)
    p.foot(9,T,note="연구상의 비교 기준입니다. 실제 기업 운영 정책·도입 여부와 안내의 효과는 확인하지 않았습니다.")

    # 10: compact proposed feedback cycle, explicitly future work.
    p=P(d,1280,720,DARK)
    p.text(65,43,"분류는 끝이 아니라 검증의 시작이다",39,WHITE,True,width=1150)
    p.text(67,106,"후속 검증 제안  /  실제 안내 발송 실험은 수행하지 않음",22,LIGHT,width=1140)
    p.text(67,176,"제안한 검증 루프",23,AQUA,True)
    # Loop is a proposed workflow, not a live dashboard.
    nodes=[(63,246,"행동 관측"),(363,246,"유형·위험 검토"),(363,423,"무작위 실험"),(63,423,"정책 재검토")]
    for x,y,label in nodes:
        p.rect(x,y,247,79,"#243C62")
        p.text(x+12,y+23,label,22,WHITE,True,width=223,align="center")
    p.arrow(313,285,358,AQUA,2)
    p.line(486,325,486,418,AQUA,2);p.line(480,411,486,419,AQUA,2);p.line(492,411,486,419,AQUA,2)
    p.line(360,462,315,462,AQUA,2);p.line(322,456,314,462,AQUA,2);p.line(322,468,314,462,AQUA,2)
    p.line(186,421,186,330,AQUA,2);p.line(180,338,186,330,AQUA,2);p.line(192,338,186,330,AQUA,2)
    p.text(67,348,"실험: 제안 안내군과 대조군을 비교",16,LIGHT,width=540,align="center")
    p.text(657,176,"정확히 남겨둔 한계",23,AQUA,True)
    for j,(a,b) in enumerate([("인과효과","위험 포착은 안내의 효과를 입증하지 않음"),("경제성","결제 시점·금액 부재로 매출 귀속 불가"),("재현 범위","원시 기록부터의 전체 독립 재현 미확인")]):
        y=232+j*98
        p.text(657,y,a,19,LIGHT,True)
        p.text(657,y+29,b,22,WHITE,width=550,lead=31)
    p.text(67,560,"유형은 안내를 설명하고, 위험은 우선순위를 정한다.",30,WHITE,True,width=1146)
    p.foot(10,T,dark=True,note="루프는 후속 제안입니다. 충분한 실험 기록과 비용 정보가 확보되면 정책 변경 여부를 검토합니다.")
    d.set_metadata({"title":"공유오피스 고객 행동 분석 및 프로모션 의사결정 최적화","author":"방세민","subject":"Portfolio case presentation"})
    d.save(out,garbage=4,deflate=True);d.close()

def report(out,m):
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
    p.para(55,389,"무료체험 고객의 이용 행동에 맞춰 후속 안내를 설계할 수 있는지 검토했습니다. 세션 단위 행동 유형과 초기 미재방문 위험을 바탕으로 후속 안내 및 선별 기준을 제안했습니다.",684,18)
    p.line(55,486,739,486,RULE)
    p.text(55,504,"개인 기여",18,BLUE,True)
    p.text(55,542,"조건부 군집 설계",26,bold=True)
    p.para(55,587,"행동 피처를 설계하고 방문일과 세션 기준을 비교했습니다. 단회·반복 이용의 피처를 분리한 모델을 제안하고 분리도와 안정성을 검토했습니다.",323,16)
    p.line(397,506,397,756,RULE)
    p.text(420,504,"팀의 의사결정",18,BLUE,True)
    p.text(420,542,"비교 규칙 유지",26,bold=True)
    p.para(420,587,"동일 일별 선별 규모에서 예측 모델이 연구상의 비교 규칙보다 더 많은 위험 사례를 포착하지 못했습니다. 팀은 비교 기준을 유지하도록 제안했습니다.",319,16)
    p.line(55,756,739,756,RULE)
    p.text(55,779,"분석의 범위",19,BLUE,True)
    p.para(55,816,"세션 정의, 위험 예측 결과 통합 및 운영 제안은 팀 공동 작업입니다. 실제 안내 발송과 효과 측정은 수행하지 않아 결과는 고객 유형 설계와 운영 의사결정 제안에 한정됩니다.",684,16)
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
    p.para(55,510,"분석 단위는 고유 인원이 아닌 체험 신청 회차입니다. 팀은 입·퇴실 연결, 누락·중복과 외출 공백을 검토해 세션별 재실시간을 산출했습니다. 도식은 설명용이며, 실제 세션 분리는 공백 기준에 달려 있습니다.",684,16,MUTED)
    p.line(55,602,739,602,RULE)
    p.section(55,620,"피처의 정의")
    # table
    p.rect(55,659,684,38,DARK)
    for x,t in [(66,"행동 피처"),(307,"단회"),(500,"반복")]:p.text(x,668,t,15,WHITE,True)
    for i,(t,a,b) in enumerate([("평균 재실시간","사용","사용"),("변동폭 = 최장 - 최단","비교 불가","사용 (0 가능)"),("세션 수","분기 기준","분기 기준")]):
        y=697+i*54
        p.rect(55,y,684,54,PALE if i%2==0 else WHITE)
        p.text(67,y+13,t,17,bold=True,width=229)
        p.text(307,y+13,a,16,INK,width=190)
        p.text(500,y+13,b,16,INK,width=220)
        p.line(55,y+54,739,y+54,RULE)
    p.text(55,879,"설계 판단",18,BLUE,True)
    p.para(55,913,"단회의 구조적 결측을 0으로 대체하면 변동폭의 의미 차이가 사라집니다. 다만 세션 수로 빈도 차이를 구별할 수는 있습니다. 세션 수로 먼저 분리하고 각 분기에 적절한 피처를 사용했습니다. 기록이 부족한 고객은 강제 분류하지 않았습니다.",684,16)

    # 3: personal analytic decisions and alternatives
    p=P(d,W,H);p.rh("후보 비교와 모델 선택",3,"개인 담당: 피처 설계와 대안 모델 평가, 최종 군집 제안")
    p.section(55,186,"분석 과정")
    for i,(lab,desc) in enumerate([
        ("단위 재검토","방문일과 세션 기반 피처 비교"),
        ("대안 탐색","K-means, GMM, K-medoids 및 변환·군집 수 비교"),
        ("피처 검토","순위 상관과 중복 축소를 검토하고 달력 변수는 해석에 활용")]):
        y=224+i*65
        p.dot(63,y+12,4,BLUE)
        if i<2:p.line(63,y+18,63,y+64,RULE,2)
        p.text(82,y,lab,17,BLUE,True,width=141)
        p.text(235,y,desc,16,width=500,lead=24)
    p.section(55,428,"최종 후보 비교  /  정성적 판단")
    for i,(lab,desc) in enumerate([
        ("통합 3군집","간결하고 안정적인 대안이나 반복 단시간 분리 부족"),
        ("조건부 4군집","반복 단시간 독립 해석 가능 · 팀 채택"),
        ("통합 5군집","분리도는 높았으나 일부 재표집에서 배정 불안정")]):
        y=465+i*69
        p.rect(55,y,684,65,PALE if i==1 else WHITE)
        p.text(70,y+12,lab,18,BLUE if i==1 else INK,True,width=180)
        p.text(260,y+12,desc,16,width=465,lead=23)
        p.line(55,y+65,739,y+65,RULE)
    p.section(55,697,"최종 조건부 GMM 구성")
    p.rect(55,733,684,36,DARK)
    for x,t in [(66,"항목"),(200,"단회 이용"),(465,"반복 이용")]:p.text(x,741,t,15,WHITE,True)
    for i,(label,a,b) in enumerate([("피처","평균 재실시간","평균 + 변동폭"),("변환","log1p + StandardScaler","log1p + RobustScaler"),("모델","GMM 2성분 / full","GMM 2성분 / tied")]):
        y=769+i*46
        p.rect(55,y,684,46,PALE if i%2==0 else WHITE)
        p.text(66,y+10,label,15,bold=True,width=126)
        p.text(200,y+10,a,14,width=260)
        p.text(465,y+10,b,14,width=268)
        p.line(55,y+46,739,y+46,RULE)
    p.rect(55,924,684,99,DARK)
    p.text(72,935,"선정 기준: 필요한 행동 유형을 설명할 수 있는가?",19,AQUA,True,width=650)
    p.para(72,974,"군집 분리 점수만 최적화하지 않고 대응 가설에 필요한 행동 유형을 구분하도록 설계했습니다. 성분은 평균 재실시간 순서로 해석했습니다.",649,14,WHITE)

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
    p.para(155,822,"저장된 세션에서 재학습한 군집 배정의 일치를 검토했습니다. 낮은 소속 확률은 경계 검토 신호로 해석했습니다.",566,16)
    p.line(73,897,721,897,RULE)
    p.text(73,914,"미확인",16,ORANGE,True)
    p.para(155,911,"원시 출입 기록부터의 전체 재현은 미확인입니다. 일부 탐색 모델의 저장 점수는 재현되지 않았습니다. 라벨 일치 자체는 정답률이나 미래 성능을 뜻하지 않습니다.",566,16)

    # 5: structural comparison, with exactly the same cohort for both models.
    p=P(d,W,H);p.rh("합성 예제의 유형 구분 비교",5,"별도 생성한 후속 구간 · 실제 기업 데이터 또는 실제 모델 성능이 아님")
    p.rect(55,187,684,95,PALE)
    p.text(72,200,"통합 군집과 조건부 군집은 무엇이 다른가?",20,BLUE,True)
    p.para(72,238,"노트북 후반의 보조 구현으로 두 가지 4군집 모델을 비교했습니다.",650,15)
    chart_partitions(p,m,55,301,684,560,large=False)
    p.line(55,882,739,882,RULE)
    p.text(55,900,f"혼합 군집: 통합 {m['mixed_baseline']}개  /  조건부 {m['mixed_type']}개",23,BLUE,True)
    p.para(55,942,f"배정된 합성 사례 {m['assigned']}건을 표시하고 미배정 {m['unassigned']}건은 제외했습니다. 조건부 모델의 단회·반복 분리는 사전 분기 구조의 결과입니다. 더 높은 정확도나 실제 성과를 입증하지 않습니다.",684,15)
    # 6: synthetic metrics regenerated at build time.
    p=P(d,W,H);p.rh("공개 구현의 합성 검증",6,"실제 기업 데이터나 실제 프로젝트 성능이 아닌 별도 합성 예제")
    p.rect(55,186,684,76,PALE)
    p.text(72,195,"합성 데이터 결과",18,BLUE,True)
    p.text(72,226,"원본 성능을 대체하지 않으며 실제 모델 채택의 근거로 사용하지 않습니다.",15,MUTED,width=650)
    for idx,(title,k,caption) in enumerate([
        ("검증 구간 Silhouette","Silhouette","보고서용 비교는 로그 변환한 세션 수·평균·변동폭을 표준화했습니다."),
        ("재표집 평균 ARI","mean ARI","전체 학습 표본의 80%를 20회 재표집했습니다. 후보 탐색과 별도입니다.")]):
        y=289+idx*246
        p.text(55,y,title,21,bold=True)
        for j,(name,key,color) in enumerate([("K-means","baseline",MID),("조건부 GMM","type",BLUE)]):
            v=float(m['scores'].loc[key,k]); yp=y+56+j*55
            p.text(55,yp,name,16,INK,width=135)
            p.rect(197,yp+5,438,23,LGRAY)
            p.rect(197,yp+5,438*max(0,v),23,color)
            p.text(648,yp-1,f"{v:.4f}",17,INK,True,width=90,align="right")
        p.text(197,y+169,"0",12,MUTED)
        p.text(605,y+169,"1.0",12,MUTED,width=30,align="right")
        p.text(55,y+195,caption,15,MUTED,width=684)
        p.line(55,y+231,739,y+231,RULE)
    p.text(55,786,f"{m['psi']:.4f}",38,BLUE,True)
    p.text(245,793,"후속 합성 구간 평균 재실시간 PSI",18,bold=True,width=494)
    p.para(245,830,"가상 분포 변화가 있어 후속 구간에서 유형 해석을 재검토할 필요가 있습니다.",494,15)
    p.line(55,892,739,892,RULE)
    p.text(55,908,f"미배정 {m['unassigned']}건   /   경계 사례 {m['ambiguous']}건",21,bold=True)
    p.para(55,949,"합성 예제에서 별도 검토 대상으로 유지한 건수입니다. ARI는 배정의 안정성, PSI는 분포 변화 지표로 실제 정확도나 안내 효과를 나타내지 않습니다.",684,15,MUTED)

    # 6 business and experiments
    p=P(d,W,H);p.rh("운영 의사결정과 후속 검증",7,"고객 유형과 초기 위험의 역할을 구분하고 실제 효과는 별도로 측정")
    p.section(55,186,"시점별 운영안")
    for i,(a,b) in enumerate([("첫 방문 전","이용 시작 지원"),("첫 방문 후","해당 시점까지의 행동으로 위험 선별"),("체험 종료 후","전체 행동 유형으로 안내 가설 검토")]):
        y=220+i*48
        p.text(56,y,a,17,BLUE,True,width=175)
        p.text(239,y,b,17,width=500)
        p.line(55,y+38,739,y+38,RULE)
    p.para(55,374,"팀은 다음 날 새 이용 세션 미기록 사례를 위험 사례로 정의해 사후 평가했습니다. 동일 일별 선별 규모에서 모델이 연구상의 비교 규칙보다 더 많이 포착하지 못해 팀은 비교 규칙 유지를 제안했습니다. 실제 기업 정책은 확인하지 않았습니다.",684,16)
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
    m=load_metrics()
    with tempfile.TemporaryDirectory() as tmp:
        prepare_fonts(tmp)
        presentation(dest/"presentation.pdf",m)
        report(dest/"analysis-report.pdf",m)
    print("PDFs created:",dest.resolve())

if __name__=="__main__": main()
