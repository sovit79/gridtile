(async()=>{
 const q=async(name,type)=>{
  const r=await fetch('https://cloudflare-dns.com/dns-query?name='+encodeURIComponent(name)+'&type='+type,{headers:{accept:'application/dns-json'}});
  const j=await r.json(); return (j.Answer||[]).map(x=>x.data);
 };
 console.log('TXT @:', await q('gridtile.xyz','TXT'));
 console.log('A:', await q('gridtile.xyz','A'));
 console.log('AAAA:', await q('gridtile.xyz','AAAA'));
})();
