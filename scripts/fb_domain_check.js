const A=require(process.env.APPDATA+'/npm/node_modules/firebase-tools/lib/auth.js');
const SC=require(process.env.APPDATA+'/npm/node_modules/firebase-tools/lib/scopes.js');
(async()=>{
  const scopes=(SC.FIREBASE_DEFAULT_SCOPES||[SC.OPENID,SC.EMAIL,'https://www.googleapis.com/auth/firebase']).slice();
  const acc=A.getGlobalDefaultAccount();
  const t=await A.getAccessToken(acc.tokens.refresh_token, scopes);
  const tok=typeof t==='string'? t : t.access_token;
  const H={Authorization:'Bearer '+tok,'Content-Type':'application/json'};
  const base='https://firebasehosting.googleapis.com/v1beta1/projects/gridtile-aba57/sites/gridtile-aba57';
  let r=await fetch(base+'/domains/gridtile.xyz',{method:'DELETE',headers:H});
  console.log('delete', r.status);
  await new Promise(x=>setTimeout(x,3000));
  r=await fetch(base+'/domains',{method:'POST',headers:H,body:JSON.stringify({domainName:'gridtile.xyz', site:'gridtile-aba57'})});
  const j=await r.json();
  console.log('readd', r.status, JSON.stringify({status:j.status, dns:j.provisioning&&j.provisioning.dnsStatus, cert:j.provisioning&&j.provisioning.certStatus, msg:j.error&&j.error.message}));
})().catch(e=>console.log('ERR', e.message));
