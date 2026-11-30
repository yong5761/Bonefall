const pptxgen = require('pptxgenjs');
const fs = require('fs');
const S = JSON.parse(fs.readFileSync(process.argv[2] || 'stats.json'));
const OUT = process.argv[3] || 'Bonefall_3차발표.pptx';
const BG='1C2733', CARD='22303D', TXT='ECE8E1', MUTED='94A5B4', ACC='E0893A';
const HF='Black Han Sans', BF='Noto Sans KR';
const pres = new pptxgen(); pres.layout='LAYOUT_16x9';
pres.title='Bonefall 3차 발표'; pres.author='최승용';
const foot = (s, t) => s.addText(`Bonefall 3차 발표 · 게임공학과 2019182041 최승용 · ${t}`, {x:0.5,y:5.22,w:9,h:0.25,fontFace:BF,fontSize:9,color:MUTED,margin:0,isTextBox:true});
const head = (s, eyebrow, title) => {
  s.addText(eyebrow,{x:0.5,y:0.32,w:6,h:0.25,fontFace:BF,fontSize:11,bold:true,color:ACC,margin:0,isTextBox:true});
  s.addText(title,{x:0.5,y:0.56,w:9,h:0.6,fontFace:HF,fontSize:30,color:TXT,margin:0,isTextBox:true});
};
// cover
let s=pres.addSlide(); s.background={color:BG};
s.addImage({path:'cover.png',x:0,y:0,w:10,h:5.625});
s.addText('3차 발표 · 게임공학과 2019182041 최승용',{x:0.5,y:5.05,w:9,h:0.35,fontFace:BF,fontSize:13,color:TXT,align:'center',margin:0,isTextBox:true});
// slide 1
s=pres.addSlide(); s.background={color:BG};
head(s,'게임 소개','Bonefall');
s.addText('폭발로 적을 밀어 구덩이에 떨어뜨리는 단일 화면 퍼즐 플랫폼 액션',{x:0.5,y:1.14,w:5.2,h:0.3,fontFace:BF,fontSize:11,color:MUTED,margin:0,isTextBox:true});
const rules=[['폭발은 피해를 주지 않는다','범위 안의 적을 밀거나 당기거나 얼릴 뿐이다'],['적은 화면 밖으로 떨어져야 처치된다','장치와 지형을 이용해 구덩이로 보낸다'],['나도 같은 폭발에 밀린다','적에게 닿아도 넘어지고 밀려난다']];
rules.forEach((r,i)=>{const y=1.55+i*0.66;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE,{x:0.5,y,w:4.55,h:0.56,fill:{color:CARD},rectRadius:0.06,line:{color:CARD}});
  s.addText([{text:r[0],options:{bold:true,color:ACC,fontSize:12,breakLine:true}},{text:r[1],options:{color:TXT,fontSize:10}}],{x:0.65,y:y+0.04,w:4.3,h:0.5,fontFace:BF,margin:0,valign:'middle',isTextBox:true});
});
s.addText('조작법',{x:0.5,y:3.6,w:2,h:0.25,fontFace:BF,fontSize:12,bold:true,color:TXT,margin:0,isTextBox:true});
const keys=[['← →','이동'],['Space','점프'],['Z','폭탄 던지기'],['Shift','폭탄 교체']];
keys.forEach((k,i)=>{const x=0.5+i*1.15;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE,{x,y:3.92,w:1.05,h:0.42,fill:{color:ACC},rectRadius:0.06,line:{color:ACC}});
  s.addText(k[0],{x,y:3.92,w:1.05,h:0.42,fontFace:BF,fontSize:12,bold:true,color:BG,align:'center',valign:'middle',margin:0,isTextBox:true});
  s.addText(k[1],{x,y:4.38,w:1.05,h:0.25,fontFace:BF,fontSize:10,color:MUTED,align:'center',margin:0,isTextBox:true});
});
s.addText('스테이지 20개 · 보스 2종 · 적 5종 · 폭탄 3종 · 장치 12종',{x:0.5,y:4.78,w:4.6,h:0.25,fontFace:BF,fontSize:10,color:TXT,margin:0,isTextBox:true});
s.addImage({path:'shot_bomb.png',x:5.3,y:1.2,w:4.2,h:2.36});
s.addImage({path:'shot_19.png',x:5.3,y:3.66,w:2.05,h:1.15});
s.addImage({path:'shot_boss.png',x:7.45,y:3.66,w:2.05,h:1.15});
s.addText('실행 화면: 2스테이지, 19스테이지, 10스테이지 보스',{x:5.3,y:4.88,w:4.2,h:0.22,fontFace:BF,fontSize:9,color:MUTED,margin:0,isTextBox:true});
foot(s,'게임 소개');
s.addNotes('Bonefall은 폭발로 적을 밀어서 구덩이에 떨어뜨리는 플랫폼 액션 게임입니다. 폭탄은 피해를 주지 않고 밀거나 당기기만 하고, 적은 화면 밖으로 떨어져야 처치됩니다. 플레이어도 폭발에 같이 밀립니다. 방향키로 이동하고 스페이스로 점프, Z로 폭탄을 던지고 Shift로 폭탄 종류를 바꿉니다.');
// slide 2
s=pres.addSlide(); s.background={color:BG};
head(s,'Git 개발 통계','11월 2일부터 '+S.total+'회 커밋');
const fmt=d=>{const [y,m,dd]=d.split('-');return `${+m}월 ${+dd}일`;};
s.addImage({path:'audit_block.png',x:1.3,y:1.3,w:7.4,h:3.79});
foot(s,'Git 통계 (audit.py 보고서 기준)');
s.addNotes(`개발은 11월 2일에 시작해 ${S.period}일 동안 진행했고 총 커밋은 ${S.total}회입니다. 기능을 붙이고 다듬은 날에 커밋이 몰려 있습니다.`);
pres.writeFile({fileName:OUT}).then(()=>console.log('ok',OUT));
