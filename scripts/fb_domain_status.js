const A=require(process.env.APPDATA+'/npm/node_modules/firebase-tools/lib/auth.js');
const SC=require(process.env.APPDATA+'/npm/node_modules/firebase-tools/lib/scopes.js');
(async()=>{
  const scopes=(SC.FIREBASE_DEFAULT_SCOPES||[SC.OPENID,SC.EMAIL,'https://www.googleapis.com/auth/firebase']).slice();
  const acc=A.getGlobalDefaultAccount();
  const t=await A.getAccessToken(acc.tokens.refresh_token, scopes);
  const tok=typeof t==='string'? t : t.access_token;
  const r=await fetch('https://firebasehosting.googleapis.com/v1beta1/projects/gridtile-aba57/sites/gridtile-aba57/domains/gridtile.xyz',{headers:{Authorization:'Bearer '+tok}});
  const j=await r.json();
  console.log(JSON.stringify({status:j.status, prov:j.provisioning}, null, 1));
})().catch(e=>console.log('ERR', e.message));
