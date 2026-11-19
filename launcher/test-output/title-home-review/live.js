const files='../../../files/',site='../../../index.html',game='https://unityroom.com/games/sliding-space-parking',shot=files+'images/sliding-space-parking-store-gameplay.jpg',view=document.querySelector('#view');
const btn=(url,label,primary=false)=>`<a class="btn ${primary?'primary':''}" href="${url}">${label}</a>`;
const games=[['sliding-space-parking','すべる宇宙駐車場','App Store公開','#parking'],['v-link-battle','V-Link Battle','神ゲーエボリューション 1次審査通過',site+'#featured-works'],['sanshoku-bunki','三色の分岐係','仕分けゲーム',site+'#game-sanshoku-bunki']];
const tile=([id,title,info,url])=>`<a class="tile" href="${url}"><img src="${files}game-icons/${id}.png" alt=""><span><strong>${title}</strong><small>${info}</small></span></a>`;
const cats=`<nav class="cats"><a href="#games">制作ゲーム</a><a href="${site}#proposals">企画書</a><a href="${site}#specifications">仕様書</a><a href="../../../ideas.html">ゲームアイデア</a><a href="${site}#about">自己紹介</a></nav>`;
let dispose,token=0,from='home',lastVerb='すべて';const positions=new Map();
document.addEventListener('click',e=>{const a=e.target.closest('a');if(a){const here=location.hash.slice(1)||'title';positions.set(here,scrollY);if(a.hash==='#parking')from=here}});
function render(){dispose?.();dispose=null;const t=++token,r=location.hash.slice(1)||'title';
if(r==='title')view.innerHTML=`<section class="intro"><img class="peek" alt="氷ノあめ" src="ame-peek.png"><span class="key">ゲームプランナー志望</span><h1>ゲーム企画<br>ゲーム企画ポートフォリオ</h1>${btn('#home','ポートフォリオを開く',true)}<a href="#parking">代表作をすぐ見る →</a></section><h2>代表作</h2><div class="tiles">${games.map(tile).join('')}</div>`;
else if(r==='parking'){view.innerHTML=`<article class="detail"><a href="#${from}">← 戻る</a><p class="key">App Store公開作品</p><h1>すべる宇宙駐車場</h1><p>慣性で滑る宇宙船を、逆噴射で駐車枠に止める。</p><p><b>私の担当：</b>企画立案・整理、画像作成、SE　｜　4人制作・Unity</p><div class="annot"><img class="photo" src="${shot}" alt="すべる宇宙駐車場のプレイ画面"><button class="pin" style="top:48%;left:45%" aria-label="企画メモ1">1</button><button class="pin" style="top:67%;left:61%" aria-label="企画メモ2">2</button></div><div class="memo" aria-live="polite"></div><button id="toggle">画面だけ見る</button><div class="links">${btn(game,'unityroomで遊ぶ',true)}<a href="${files}sliding-space-parking_spec.pdf">仕様書</a><a href="#home">ホームへ戻る</a></div></article>`;const memo=view.querySelector('.memo'),pins=[...view.querySelectorAll('.pin')],toggle=view.querySelector('#toggle'),notes=['① 慣性：操作をやめても船は進む。枠までの距離を見て、到着する前に逆噴射を始める。','② 駐車：船を枠まで運ぶだけでなく、そこで止まれる速度に調整する。'];memo.textContent=notes[0];pins.forEach((p,i)=>p.onclick=()=>memo.textContent=notes[i]);toggle.onclick=()=>{memo.hidden=!memo.hidden;pins.forEach(p=>p.hidden=memo.hidden);toggle.textContent=memo.hidden?'企画メモを見る':'画面だけ見る'};}
else if(r!=='games'){view.innerHTML=`<span class="key">GAME PLANNER PORTFOLIO</span><h1>${r==='games'?'制作ゲーム':'ホーム'}</h1>${cats}<div class="layout"><article class="featured"><a href="#parking"><img class="photo" src="${shot}" alt="すべる宇宙駐車場のプレイ画面"></a><span class="key">代表作　/　App Store公開</span><h2>すべる宇宙駐車場</h2><p>慣性で滑る船を、逆噴射でぴたりと駐車。</p><p>担当：企画立案・整理、画像作成、SE　｜　4人制作</p><div class="links">${btn(game,'遊ぶ',true)}${btn('#parking','作品を見る')}</div></article><aside class="rail">${games.slice(1).map(tile).join('')}<div id="ame-stage"></div></aside></div><p><a href="${site}#works">制作ゲームをすべて見る →</a></p>`;}
if(r==='games'){
 const catalog=[games[0],games[1],games[2],['futago','双子','リンク型コマンドバトル',site+'#game-futago'],['line-boundary','線のこちら側／向こう側','境界線を使うパズル',site+'#game-line-boundary'],['hanten-assassination','反転暗殺','アクション',site+'#game-hanten-assassination'],['teruteru-wars','てるてるウォーズ','制作作品',site+'#game-teruteru-wars'],['bug-hunter','バグハンター','指示式の昆虫バトル',site+'#game-bug-hunter'],['hekorhythm','へこリズム','リズムゲーム',site+'#game-hekorhythm']];
 const filters={'すべて':null,'止める':'sliding-space-parking','つなぐ':'futago','分ける':'line-boundary'};
 view.innerHTML='<h1>制作ゲーム</h1>'+cats+'<div class="links" role="group" aria-label="遊びで絞り込む"></div><div class="tiles" aria-live="polite"></div>';
 const controls=view.querySelector('.links'),list=view.querySelector('.tiles');
 function filter(label){lastVerb=label;const id=filters[label];list.innerHTML=catalog.filter(item=>!id||item[0]===id).map(item=>tile(item).replace('hanten-assassination.png','hanten-assassination.jpeg')).join('');for(const b of controls.children)b.setAttribute('aria-pressed',String(b.textContent===label));history.replaceState({...history.state,verb:label},'')}
 for(const label of Object.keys(filters)){const b=document.createElement('button');b.textContent=label;b.onclick=()=>filter(label);controls.append(b)}filter(Object.hasOwn(filters,history.state?.verb)?history.state.verb:lastVerb);
}
if(r==='title'||r==='home'){
 const intro=view.querySelector('.intro');
 const stage=view.querySelector('#ame-stage')||document.createElement('div');
 if(intro){intro.querySelector('.peek')?.remove();stage.className='title-hosts';intro.prepend(stage)}
 else{stage.className='home-hosts';view.querySelector('.cats').after(stage)}
 import('./puppet/puppet.js').then(async m=>{if(t!==token)return;const clean=await m.mount(stage,{mode:r});if(t!==token)clean?.();else dispose=clean}).catch(console.error)
}
requestAnimationFrame(()=>scrollTo(0,positions.get(r)||0))}
addEventListener('hashchange',render);render();
