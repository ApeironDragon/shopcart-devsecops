"""Visual storefront for ShopCart. Pure presentation: every page calls the JSON API
defined in app.py. No security logic lives here, so it changes none of the flaws or fixes."""
from flask import Response, g

NAV = """
<header class="nav">
  <a class="brand" href="/">&#9889; ShopCart</a>
  <nav>
    <a href="/">Shop</a>
    <a href="/orders">My orders</a>
    <a href="/admin">Admin</a>
    <span id="account"></span>
  </nav>
</header>
<script>
(function () {
  const u = localStorage.getItem('scart_user');
  const el = document.getElementById('account');
  if (!el) return;
  el.innerHTML = u ? `<span class="who">${u}</span> <a href="#" id="logout">Logout</a>`
                   : `<a href="/login">Login</a>`;
  const lo = document.getElementById('logout');
  if (lo) lo.addEventListener('click', e => { e.preventDefault(); logout(); });
})();
function logout(){ localStorage.removeItem('scart_token'); localStorage.removeItem('scart_user'); location.href='/'; }
function authHeaders(){ const t=localStorage.getItem('scart_token'); return t?{'Authorization':'Bearer '+t}:{}; }
</script>
"""

def page(title, body):
    html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>" + title + " &middot; ShopCart</title>"
            "<link rel='stylesheet' href='/static/style.css'></head><body>"
            + NAV + "<main class='container'>" + body + "</main></body></html>")
    # Stamp this request's nonce on every inline script so the CSP allows them
    html = html.replace("<script>", f"<script nonce='{g.csp_nonce}'>")
    return Response(html, mimetype="text/html")

HOME = """
<section class="hero">
  <h1>Gaming gear, delivered.</h1>
  <p class="sub">Mice, headsets, keyboards and controllers for serious play.</p>
  <form class="search" action="/search" method="get">
    <input name="q" placeholder="Search products..." aria-label="Search">
    <button>Search</button>
  </form>
</section>
<div id="grid" class="grid">Loading...</div>
<script>
fetch('/api/products').then(r=>r.json()).then(items=>{
  const g=document.getElementById('grid');
  if(!Array.isArray(items)||!items.length){g.textContent='No products.';return;}
  g.innerHTML=items.map(p=>`
    <article class="card">
      <div class="thumb">&#127918;</div>
      <h3>${p.name}</h3>
      <p class="cat">${p.category}</p>
      <p class="price">${p.price} TND</p>
      <button class="buy" data-id="${p.id}">Buy now</button>
    </article>`).join('');
  g.querySelectorAll('.buy').forEach(b => b.addEventListener('click', () => buy(Number(b.dataset.id))));
});
function buy(id){
  if(!localStorage.getItem('scart_token')){ location.href='/login'; return; }
  fetch('/api/checkout',{method:'POST',headers:Object.assign({'Content-Type':'application/json'},authHeaders()),
    body:JSON.stringify({product_id:id,quantity:1})})
   .then(r=>r.json()).then(o=>{ if(o.id){ location.href='/order/'+o.id; } else { alert('Could not order: '+(o.error||'error')); } });
}
</script>
"""

LOGIN = """
<h1>Sign in</h1>
<form id="login" class="form">
  <label>Username <input id="u" autocomplete="username"></label>
  <label>Password <input id="p" type="password" autocomplete="current-password"></label>
  <button>Sign in</button>
  <p id="msg" class="msg"></p>
</form>
<script>
document.getElementById('login').addEventListener('submit',e=>{
  e.preventDefault();
  fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({username:u.value,password:p.value})})
  .then(r=>r.json()).then(d=>{
    if(d.token){localStorage.setItem('scart_token',d.token);localStorage.setItem('scart_user',u.value);location.href='/orders';}
    else msg.textContent='Login failed.';
  });
});
</script>
"""

ORDERS = """
<h1>My orders</h1>
<div id="out" class="out">Loading...</div>
<script>
fetch('/api/orders',{headers:authHeaders()}).then(r=>r.json()).then(d=>{
  const o=document.getElementById('out');
  if(!Array.isArray(d)){ o.textContent='Please sign in to see your orders.'; return; }
  if(!d.length){ o.innerHTML='No orders yet. <a href="/">Start shopping</a>.'; return; }
  o.innerHTML='<table class="tbl"><tr><th>Order</th><th>Product</th><th>Qty</th><th>Total</th><th></th></tr>'+
    d.map(x=>`<tr><td>#${x.id}</td><td>${x.product}</td><td>${x.quantity}</td><td>${x.total} TND</td>`+
             `<td><a href="/order/${x.id}">View</a></td></tr>`).join('')+'</table>';
});
</script>
"""

ORDER = """
<h1 id="title">Order</h1>
<div id="out" class="out">Loading...</div>
<p class="back"><a href="/orders">&larr; Back to my orders</a></p>
<script>
const id=location.pathname.split('/').pop();
document.getElementById('title').textContent='Order #'+id;
fetch('/api/orders/'+id,{headers:authHeaders()}).then(r=>r.json()).then(d=>{
  const o=document.getElementById('out');
  if(d.error){ o.textContent=d.error; return; }
  o.innerHTML=`<p><b>Product:</b> ${d.product}</p><p><b>Quantity:</b> ${d.quantity}</p>`+
    `<p><b>Total:</b> ${d.total} TND</p><hr><p class="cat">Shipping to</p>`+
    `<p>${d.username}</p><p>${d.email}</p><p>${d.address}</p>`;
});
</script>
"""

ADMIN = """
<h1>Admin &middot; users</h1>
<div id="out">Loading...</div>
<script>
fetch('/api/admin/users',{headers:authHeaders()}).then(r=>r.json()).then(d=>{
  if(!Array.isArray(d)){ out.textContent=d.error||'forbidden'; return; }
  out.innerHTML='<table class="tbl"><tr><th>id</th><th>username</th><th>role</th><th>email</th></tr>'+
    d.map(u=>`<tr><td>${u.id}</td><td>${u.username}</td><td>${u.role}</td><td>${u.email}</td></tr>`).join('')+'</table>';
});
</script>
"""

def register_frontend(app):
    app.add_url_rule("/", "home", lambda: page("Shop", HOME))
    app.add_url_rule("/login", "login_page", lambda: page("Sign in", LOGIN))
    app.add_url_rule("/orders", "orders_page", lambda: page("My orders", ORDERS))
    app.add_url_rule("/order/<int:oid>", "order_page", lambda oid: page("Order", ORDER))
    app.add_url_rule("/admin", "admin_page", lambda: page("Admin", ADMIN))
