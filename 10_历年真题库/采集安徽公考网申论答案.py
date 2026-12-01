from __future__ import annotations
import csv,re
from datetime import date
from pathlib import Path
import requests
from lxml import html

ROOT=Path(__file__).resolve().parent.parent
LIB=ROOT/'10_历年真题库'
OUT=LIB/'03_答案与解析_按机构'/'安徽公考网'/'安徽省考'
SRC=LIB/'90_来源与覆盖清单'/'机构答案与题库来源.csv'
ITEMS=[
 ('2017','A卷','2017安徽公务员考试申论A卷_安徽公考网答案要点.md','https://www.ahgkw.cn/shiti/sk/2017-04-25/8189.html'),
 ('2017','B卷','2017安徽公务员考试申论B卷_安徽公考网答案要点.md','https://www.ahgkw.cn/shiti/sk/2017-04-25/8190.html'),
 ('2018','A卷','2018安徽公务员考试申论A卷_安徽公考网答案要点.md','https://www.ahgkw.cn/shiti/sk/2018-08-22/9674.html'),
 ('2018','B卷','2018安徽公务员考试申论B卷_安徽公考网答案要点.md','https://www.ahgkw.cn/shiti/sk/2018-08-22/9673.html'),
]

def clean_text(node):
 lines=[]
 for x in node.xpath('.//text()'):
  s=' '.join(x.replace('\xa0',' ').split())
  if s and (not lines or lines[-1]!=s):lines.append(s)
 return '\n'.join(lines)

def save(year,form,filename,url):
 r=requests.get(url,headers={'User-Agent':'Mozilla/5.0'},timeout=45);r.raise_for_status();d=html.fromstring(r.content)
 nodes=d.xpath('//div[contains(@class,"content")]')
 if not nodes:raise RuntimeError('正文区缺失')
 texts=[]
 for n in nodes:
  t=clean_text(n)
  if t:texts.append(t)
 text=max(texts,key=len)
 if not any(tag in text for tag in ('答案要点','参考要点','【安徽公考网答案要点】')):raise RuntimeError('答案/参考要点未找到')
 # Remove common footer and preserve the explanatory/answer body.
 for marker in ['关键词：\n手机扫码查看或分享本文','关键词：\n手机扫码查看或分享']:
  if marker in text:text=text.split(marker,1)[0]
 folder=OUT/year/'申论';folder.mkdir(parents=True,exist_ok=True)
 path=folder/filename
 path.write_text('\n'.join([
  f'# {year} 安徽申论{form}：安徽公考网答案要点','',
  '- 机构/整理方：安徽公考网',
  '- 资料类型：公开网页答案要点',
  '- 说明：网页提供参考答案或要点，属于机构/网站整理，并非官方评分答案',
  f'- 来源页面：{url}',f'- 采集日期：{date.today().isoformat()}',f'- 字数：{len(text)}','',text,'']),encoding='utf-8')
 return {'agency':'安徽公考网','download_access':'页面公开可读','exam':'01_安徽省考','form_label':form,
  'status':'公开网页答案要点已保存','subject':'申论','title':path.stem,'url':url,'year':year,
  'local_path':path.relative_to(ROOT).as_posix(),'answer_hits':f'答案要点:{text.count("答案要点")}','text_path':path.relative_to(ROOT).as_posix()}

def update(rows):
 existing=[]
 if SRC.exists():
  with SRC.open(encoding='utf-8-sig',newline='') as f:existing=list(csv.DictReader(f))
 by={(r.get('agency',''),r.get('url',''),r.get('local_path','')):r for r in existing}
 for r in rows:by[(r['agency'],r['url'],r['local_path'])]=r
 merged=list(by.values());fields=sorted({k for r in merged for k in r})
 with SRC.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(merged)
 return len(merged)

def main():
 rows=[save(*item) for item in ITEMS];total=update(rows)
 for r in rows:print(r['year'],r['form_label'],r['answer_hits'],r['local_path'])
 print('saved',len(rows),'source_rows',total)

if __name__=='__main__':main()
