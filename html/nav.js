
(function(){
  var root=document.documentElement;
  var saved=localStorage.getItem('theme');
  if(saved){root.setAttribute('data-theme',saved);}
  if(localStorage.getItem('navCollapsed')==='1'){
    document.body.classList.add('nav-collapsed');
  }
  function toggleTheme(){
    var cur=root.getAttribute('data-theme');
    var auto=!cur||(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
    var next=cur?(cur==='dark'?'light':'dark'):(auto==='dark'?'light':'dark');
    root.setAttribute('data-theme',next);
    localStorage.setItem('theme',next);
  }
  var t=document.getElementById('themeBtn');
  if(t)t.addEventListener('click',toggleTheme);
  var tm=document.getElementById('themeBtnM');
  if(tm)tm.addEventListener('click',toggleTheme);
  var mb=document.getElementById('moreBtn'),mm=document.getElementById('moreMenu');
  if(mb&&mm){
    mb.addEventListener('click',function(e){e.stopPropagation(); mm.hidden=!mm.hidden;});
    mm.addEventListener('click',function(e){e.stopPropagation();});
    document.addEventListener('click',function(){mm.hidden=true;});
  }
  var m=document.getElementById('menuBtn'),o=document.getElementById('overlay'),s=document.getElementById('sidebar');
  function closeNav(){document.body.classList.remove('nav-open');}
  if(m)m.addEventListener('click',function(){
    if(window.matchMedia('(min-width:900px)').matches){
      var collapsed=document.body.classList.toggle('nav-collapsed');
      localStorage.setItem('navCollapsed', collapsed?'1':'0');
    }else{
      document.body.classList.toggle('nav-open');
    }
  });
  if(o)o.addEventListener('click',closeNav);
  if(s)s.addEventListener('click',function(e){if(e.target.tagName==='A')closeNav();});
})();
