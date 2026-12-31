'use strict'
;(() => {
 const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)]
 const en=document.body.dataset.lang==='en',t=(z,e)=>en?e:z
 const menu=$('#menubtn'), nav=$('#nav')
 function expand(on){menu.setAttribute('aria-expanded',String(on));nav.classList.toggle('show',on)}
 menu.onclick=()=>expand(!nav.classList.contains('show'))
 document.addEventListener('click',e=>{if(!menu.contains(e.target))expand(false)})
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('show')){expand(false);menu.focus()}})
 const video=$('#demo'),play=$('#play'),buttons=all('[data-demo]')
 const path=video.getAttribute('src').slice(0,video.getAttribute('src').lastIndexOf('/')+1)
 function start(){play.hidden=true;video.controls=true;video.play().catch(()=>{play.hidden=false})}
 function demo(i){
  const b=buttons[i]; if(!b)return
  if(b.getAttribute('aria-pressed')!=='true'){
   const src=path+b.dataset.slug+'-'+(en?'en':'zh')
   video.pause();$('.altmedia').hidden=true;$('#altvideo').href=src+'.mp4';video.poster=src+'.jpg';video.src=src+'.mp4'
   video.title=b.querySelector('b').textContent;video.load()
   $('#demo-detail').textContent=b.dataset.note
   buttons.forEach(x=>x.setAttribute('aria-pressed',String(b===x)))
  }else{video.currentTime=0}
  start()
 }
 buttons.forEach((b,i)=>b.addEventListener('click',()=>demo(i)))
 all('[data-jump]').forEach(a=>a.addEventListener('click',()=>demo(Number(a.dataset.jump))))
 const requested=new URLSearchParams(location.search).get('demo')
 const chosen=buttons.findIndex(b=>b.dataset.slug===requested)
 if(chosen>0){
  const b=buttons[chosen]
  buttons.forEach(x=>x.setAttribute('aria-pressed',String(b===x)))
  const src=path+b.dataset.slug+'-'+(en?'en':'zh')
  video.src=src+'.mp4';video.poster=src+'.jpg';video.title=b.querySelector('b').textContent
  $('#demo-detail').textContent=b.dataset.note;$('#altvideo').href=src+'.mp4'
 }
 play.onclick=start;video.controls=false;play.hidden=false;video.addEventListener('click',()=>{if(!video.controls)start()})
 video.addEventListener('play',()=>{play.hidden=true;video.controls=true})
 video.addEventListener('ended',()=>{video.controls=false;play.hidden=false})
 video.addEventListener('error',()=>{play.hidden=true;video.controls=true;$('.altmedia').hidden=false;$('#demo-detail').textContent=t('暂时无法播放，请在 GitHub 查看演示。','Playback unavailable. View demos on GitHub.')})
 const os=all('.switch [role=tab]')
 function choose(btn){
   os.forEach(b=>{const selected=b===btn;b.setAttribute('aria-selected',String(selected));b.tabIndex=selected?0:-1;document.getElementById(b.getAttribute('aria-controls')).hidden=!selected})
 }
 os.forEach((b,i)=>{b.onclick=()=>choose(b);b.onkeydown=e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();const to=os[e.key==='Home'?0:e.key==='End'?1:1-i];choose(to);to.focus()}}})
 const windows=/Windows/i.test(navigator.userAgent)
 document.body.classList.toggle('windows',windows)
 choose(os[windows?1:0])
 const query=$('#query'),filters=all('.filters button'),tools=all('.toolgrid li'),more=$('#more'),count=$('#count')
 let kind='all',expanded=false
 const normal=v=>v.toLowerCase().replace(/[\s._\-\/]/g,'')
 const top=['compress','mp3','ocr','srt','merge','sort','cutout','names','list']
 tools.sort((a,b)=>{const n=x=>{const k=top.indexOf(x.dataset.words.split(' ')[0]);return k<0?100:k};return n(a)-n(b)})
 const grid=$('.toolgrid')
 tools.forEach(x=>grid.append(x))
 const words=tools.map(x=>normal(x.dataset.words))
 function showTools(){
  let total=0,limit=9
  const q=query.value.trim().toLowerCase().split(/\s+/).map(normal).filter(Boolean)
  tools.forEach((item,i)=>{
    const matched=(kind==='all'||item.dataset.group===kind)&&q.every(token=>words[i].includes(token))
    if(matched)total++
    item.hidden=!matched||(!expanded&&total>limit)
  })
  more.hidden=total<=limit
  more.setAttribute('aria-expanded',String(expanded))
  more.firstChild.textContent=expanded?t('收起','Show less'):t('查看全部 '+total+' 项','See all '+total+' tools')
  count.textContent=total?t('已显示 '+(expanded?total:Math.min(total,limit))+' / '+total,'Showing '+(expanded?total:Math.min(total,limit))+' of '+total):t('未找到工具，换个词试试。','No results. Try another keyword.')
  filters.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.kind===kind)))
 }
 query.oninput=()=>{expanded=false;kind='all';showTools()}
 filters.forEach(b=>b.addEventListener('click',()=>{kind=b.dataset.kind;query.value='';expanded=false;showTools()}))
 more.addEventListener('click',()=>{expanded=!expanded;showTools();if(!expanded)$('#tools').scrollIntoView()});showTools()
})()
