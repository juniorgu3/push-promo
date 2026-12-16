var o={};var de=document.documentElement,W=window.innerWidth;
o.w=W;o.h=window.innerHeight;o.side=de.scrollWidth-de.clientWidth;
o.broken=[].slice.call(document.images).filter(function(i){return i.complete&&!i.naturalWidth&&i.getAttribute('src')&&i.offsetWidth}).map(function(i){return (i.currentSrc||i.src).slice(0,110)});
o.webp=[].slice.call(document.images).filter(function(i){return /\.webp/.test(i.currentSrc||'')}).length;
o.fonts=['900 20px "Big Shoulders Display"','800 20px "Big Shoulders Display"'].filter(function(f){try{return document.fonts.check(f)}catch(e){return false}}).length+'/2';
function lines(e){var t={},r=document.createRange();r.selectNodeContents(e);[].forEach.call(r.getClientRects(),function(c){if(c.width>1)t[Math.round(c.top/6)]=1});return Object.keys(t).length}
o.split=[].slice.call(document.querySelectorAll('a[href^="tel:"],a[href^="mailto:"]')).filter(function(a){if(!a.offsetWidth)return false;var n=[].slice.call(a.childNodes).filter(function(x){return x.nodeType===3&&/@|\d{4}/.test(x.textContent)})[0];if(!n)return false;var r=document.createRange();r.selectNodeContents(n);var s={};[].forEach.call(r.getClientRects(),function(c){s[Math.round(c.top)]=1});return Object.keys(s).length>1}).map(function(a){return a.textContent.trim()});
o.navcut=[].slice.call(document.querySelectorAll('.nav a,.subnav a,.btn,.cta,.pill')).filter(function(a){return a.offsetWidth&&!a.matches('.fan')&&(a.scrollWidth>a.clientWidth+2||(a.getBoundingClientRect().right>W+1&&!a.closest('.mc,.qs,.cr-strip')))}).map(function(a){return a.textContent.trim().slice(0,30)});
(function(){var f=document.querySelector('.fwall');if(!f)return;var b=f.getBoundingClientRect();[].forEach.call(document.querySelectorAll('.fwall .pola i'),function(e,k){var r=e.getBoundingClientRect();if(r.left<b.left-4||r.right>b.right+4)o.navcut.push('photo '+(k+1)+' outside by '+Math.round(Math.max(b.left-r.left,r.right-b.right)))})})();
var nb=document.querySelector('.newbar');if(nb)o.bar=Math.round(nb.getBoundingClientRect().bottom+window.pageYOffset);
var bi=document.querySelector('#btsImg');if(bi){var p=(bi.closest('.bts')||bi.parentNode).getBoundingClientRect(),q=bi.getBoundingClientRect();o.studio=Math.abs(p.width-q.width)<6&&Math.abs(p.height-q.height)<6}
o.forms=document.querySelectorAll('form[action*=mailerlite]').length;
return o;
