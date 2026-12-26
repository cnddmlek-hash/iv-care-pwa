// V25 full replacement for the sheet project. Do not combine with V23/V24 handlers.
// V25: owner login id is `soomedicare` (role 'owner', V24_OWNER_PASSWORD, length >= 1).
//      The owner can set each clinic's admin username and password directly
//      (V24_USER_<username> + V24_CLINIC_USER_<clinic>). Legacy clinic_<clinic> accounts still work
//      until a custom username replaces them.
var SHEET_ID = '1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM';
var CONFIG_SHEET = '설정';
var STATS_SHEET = '통계';
var CONFIG_HEADER = ['clinic_id', 'data_json', 'updated_at', 'version'];
var STATS_HEADER = ['ts', 'clinic', 'lang', 'symptoms', 'course_id', 'course_name', 'package_id', 'flags'];
var TIMEZONE = 'Asia/Seoul';
var API_VERSION = 'v25';

function nowKst_() {
  return Utilities.formatDate(new Date(), TIMEZONE, 'yyyy-MM-dd HH:mm:ss');
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

/** clinic 슬러그 정규화 — 소문자·숫자·- _ , 최대 32자. 비면 default, 형식이 틀리면 null */
function normClinic_(value, allowNull) {
  var s = String(value == null ? '' : value).trim().toLowerCase();
  if (!s) return 'default';
  if (!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(s)) return allowNull ? null : 'default';
  return s;
}

function cleanStr_(v, maxLen) {
  var s = String(v == null ? '' : v).replace(/[\r\n\t]+/g, ' ').trim();
  return s.slice(0, maxLen || 80);
}

function cleanList_(v, maxItems, maxLen) {
  var out = [];
  var list = Array.isArray(v) ? v : String(v == null ? '' : v).split(',');
  for (var i = 0; i < list.length && out.length < (maxItems || 12); i++) {
    var s = cleanStr_(list[i], maxLen || 40);
    if (s && out.indexOf(s) === -1) out.push(s);
  }
  return out;
}

function parseKst_(s) {
  var str = String(s || '').trim();
  if (!str) return 0;
  var d = new Date(str.replace(' ', 'T') + '+09:00');
  var t = d.getTime();
  if (isNaN(t)) d = new Date(str);
  t = d.getTime();
  return isNaN(t) ? 0 : t;
}

/* ---------------- 「설정」 탭 (병원별 다중 행 + 기존 단일 행 자동 이관) ---------------- */
function getConfigSheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName(CONFIG_SHEET);
  if (!sh) {
    sh = ss.insertSheet(CONFIG_SHEET);
    sh.getRange('A1:D1').setValues([CONFIG_HEADER]).setFontWeight('bold');
    sh.getRange('A2:B2').setNumberFormat('@');
    return sh;
  }
  var head = sh.getRange('A1:D1').getValues()[0];
  if (String(head[0]).trim() !== CONFIG_HEADER[0]) {
    /* v13/v14 단일 행 구조(A1:C1 = data_json | updated_at | version) → default 행으로 이관 */
    var legacy = sh.getRange('A2:C2').getValues()[0];
    if (legacy[0] !== '' && legacy[0] != null) {
      sh.getRange('A2:B2').setNumberFormat('@');
      sh.getRange('A2:D2').setValues([[
        'default',
        String(legacy[0]),
        legacy[1] ? String(legacy[1]) : '',
        Number(legacy[2]) || 0
      ]]);
    }
    sh.getRange('A1:D1').setValues([CONFIG_HEADER]).setFontWeight('bold');
    sh.getRange('A2:B2').setNumberFormat('@');
  }
  return sh;
}

function findConfigRow_(sh, clinic) {
  var last = sh.getLastRow();
  if (last < 2) return 0;
  var ids = sh.getRange(2, 1, last - 1, 1).getValues();
  for (var i = 0; i < ids.length; i++) {
    if (String(ids[i][0]).trim().toLowerCase() === clinic) return i + 2;
  }
  return 0;
}

function readConfig_(clinicValue) {
  var clinic = normClinic_(clinicValue, false);
  var sh = getConfigSheet_();
  var row = findConfigRow_(sh, clinic);
  if (!row) return { ok: true, clinic: clinic, data: null, updatedAt: '', version: 0 };
  var vals = sh.getRange(row, 1, 1, 4).getValues()[0];
  var raw = vals[1];
  var data = null;
  if (raw !== '' && raw != null) {
    var str = String(raw);
    try { data = JSON.parse(str); } catch (err) { data = str; }
  }
  return {
    ok: true,
    clinic: clinic,
    data: data,
    updatedAt: vals[2] ? String(vals[2]) : '',
    version: Number(vals[3]) || 0
  };
}

function listClinics_() {
  var sh = getConfigSheet_();
  var last = sh.getLastRow();
  var out = ['default'];
  if (last >= 2) {
    var ids = sh.getRange(2, 1, last - 1, 1).getValues();
    for (var i = 0; i < ids.length; i++) {
      var id = String(ids[i][0]).trim().toLowerCase();
      if (id && out.indexOf(id) === -1) out.push(id);
    }
  }
  return out;
}

/* ---------------- 「통계」 탭 (익명 상담 이벤트) ---------------- */
function getStatsSheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName(STATS_SHEET);
  if (!sh) {
    sh = ss.insertSheet(STATS_SHEET);
    sh.getRange('A1:H1').setValues([STATS_HEADER]).setFontWeight('bold');
    sh.setFrozenRows(1);
    sh.getRange('A2:A2').setNumberFormat('@');
    return sh;
  }
  var head = sh.getRange('A1:H1').getValues()[0];
  if (String(head[0]).trim() !== STATS_HEADER[0]) {
    sh.getRange('A1:H1').setValues([STATS_HEADER]).setFontWeight('bold');
  }
  return sh;
}

/** 익명 이벤트 1건 적재 — 화이트리스트 필드만 기록한다(이름·전화·생년월일·서명 등은 받지도 저장하지도 않음) */
function logStat_(body) {
  var ts = nowKst_();
  var clinic = normClinic_(body.clinic, false);
  var lang = ['ko', 'ja', 'zh'].indexOf(String(body.lang || '')) > -1 ? String(body.lang) : 'ko';
  var symptoms = cleanList_(body.symptoms, 12, 40).join(',');
  var courseId = cleanStr_(body.courseId, 40);
  var courseName = cleanStr_(body.courseName, 120);
  var packageId = cleanStr_(body.packageId, 40);
  var flags = cleanList_(body.contraindications, 8, 40).join(',');

  var sh = getStatsSheet_();
  var row = sh.getLastRow() + 1;
  sh.getRange(row, 1, 1, 8).setNumberFormat('@');
  sh.getRange(row, 1, 1, 8).setValues([[ts, clinic, lang, symptoms, courseId, courseName, packageId, flags].map(function(value){return /^=/.test(value)?"'"+value:value;})]);
  return { ok: true };
}

function toSortedList_(map, labelKey) {
  var out = [];
  for (var k in map) {
    if (!Object.prototype.hasOwnProperty.call(map, k)) continue;
    var item = { key: k, count: map[k] };
    if (labelKey) item[labelKey] = k;
    out.push(item);
  }
  out.sort(function (a, b) { return b.count - a.count; });
  return out;
}

function getStats_(body) {
  var clinic = String(body.clinic == null ? '' : body.clinic).trim().toLowerCase();
  if (!clinic || clinic === 'all') clinic = 'all';
  else clinic = normClinic_(clinic, false);
  var days = Number(body.days);
  if (isNaN(days)) days = 30;
  var nowMs = new Date().getTime();
  var cutoff = days > 0 ? nowMs - days * 86400000 : 0;

  var sh = getStatsSheet_();
  var last = sh.getLastRow();
  var rows = last >= 2 ? sh.getRange(2, 1, last - 1, 8).getValues() : [];

  var total = 0, flagsCount = 0;
  var symMap = Object.create(null), courseMap = Object.create(null), pkgMap = Object.create(null), langMap = Object.create(null), flagMap = Object.create(null);
  var oldest = 0, newest = 0;

  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    var t = parseKst_(r[0]);
    if (cutoff && t && t < cutoff) continue;
    if (cutoff && !t) continue;
    var cl = String(r[1] || 'default').trim().toLowerCase() || 'default';
    if (clinic !== 'all' && cl !== clinic) continue;
    total++;
    if (t) { if (!oldest || t < oldest) oldest = t; if (t > newest) newest = t; }
    var lg = String(r[2] || 'ko').trim() || 'ko';
    langMap[lg] = (langMap[lg] || 0) + 1;
    var sy = cleanList_(r[3], 20, 40);
    for (var s = 0; s < sy.length; s++) symMap[sy[s]] = (symMap[sy[s]] || 0) + 1;
    var cid = String(r[4] == null ? '' : r[4]).trim();
    var cname = String(r[5] == null ? '' : r[5]).trim();
    if (cid || cname) {
      var ck = cid || cname;
      if (!courseMap[ck]) courseMap[ck] = { id: cid, name: cname, count: 0 };
      courseMap[ck].count++;
      if (cname) courseMap[ck].name = cname;
    }
    var pid = String(r[6] == null ? '' : r[6]).trim();
    if (pid) pkgMap[pid] = (pkgMap[pid] || 0) + 1;
    var fl = cleanList_(r[7], 8, 40);
    if (fl.length) {
      flagsCount++;
      for (var f = 0; f < fl.length; f++) flagMap[fl[f]] = (flagMap[fl[f]] || 0) + 1;
    }
  }

  var byCourse = [];
  for (var key in courseMap) {
    if (Object.prototype.hasOwnProperty.call(courseMap, key)) byCourse.push(courseMap[key]);
  }
  byCourse.sort(function (a, b) { return b.count - a.count; });

  return {
    ok: true,
    stats: {
      clinic: clinic,
      days: days,
      total: total,
      flagsCount: flagsCount,
      bySymptom: toSortedList_(symMap).slice(0, 20),
      byCourse: byCourse.slice(0, 20),
      byPackage: toSortedList_(pkgMap).slice(0, 20),
      byLang: toSortedList_(langMap),
      byFlag: toSortedList_(flagMap).slice(0, 20),
      rangeFrom: oldest ? Utilities.formatDate(new Date(oldest), TIMEZONE, 'yyyy-MM-dd HH:mm') : '',
      rangeTo: newest ? Utilities.formatDate(new Date(newest), TIMEZONE, 'yyyy-MM-dd HH:mm') : '',
      generatedAt: nowKst_(),
      api: API_VERSION
    }
  };
}

// V25. Existing V24 script properties (V24_OWNER_PASSWORD, V24_ACCOUNT_<clinic>) are reused as they are.
// Run setupV24 once from the script editor if V24_OWNER_PASSWORD does not exist yet. Keep project access private.
function setupV24(){
  var p=PropertiesService.getScriptProperties();
  if(!p.getProperty('V24_OWNER_PASSWORD')) p.setProperty('V24_OWNER_PASSWORD',secret24_());
  SpreadsheetApp.openById(SHEET_ID).getId();
}
function secret24_(){
  return (Utilities.getUuid()+Utilities.getUuid()).replace(/-/g,'');
}
function digest24_(value){
  return Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,value,Utilities.Charset.UTF_8));
}
function equal24_(a,b){
  if(!a || !b || a.length!==b.length)return false;
  var x=0;
  for(var i=0;i<a.length;i++)x|=a.charCodeAt(i)^b.charCodeAt(i);
  return x===0;
}
function scope24_(id){
  return typeof id==='string' && /^[a-z0-9][a-z0-9_-]{0,31}$/.test(id) && id!=='all';
}
/* ---------------- V25 사용자 지정 병원 관리자 아이디 ---------------- */
var OWNER_USER25_='soomedicare';
var RESERVED_USERS25_={soomedicare:true,owner:true,all:true,admin:true,clinic:true,default:true};
function normUsername25_(value){
  return String(value==null?'':value).trim().toLowerCase();
}
/** 3~32자, 첫 글자 영문 소문자/숫자, 나머지 영문 소문자·숫자·_·-  / 예약어·clinic_ 접두사 차단 */
function usernameError25_(id){
  if(typeof id!=='string'||id.length<3||id.length>32)return 'INVALID_USERNAME';
  if(!/^[a-z0-9][a-z0-9_-]{2,31}$/.test(id))return 'INVALID_USERNAME';
  if(RESERVED_USERS25_[id]||id.slice(0,7)==='clinic_')return 'RESERVED_USERNAME';
  return '';
}
function readUser25_(props,username){
  var raw=props.getProperty('V24_USER_'+username);
  if(!raw)return null;
  try{
    var item=JSON.parse(raw);
    if(!item||typeof item.clinic!=='string'||!scope24_(item.clinic)||typeof item.hash!=='string'||!item.hash)return null;
    return {clinic:item.clinic,hash:item.hash};
  }catch(err){return null;}
}
function customUsername25_(props,clinic){
  var name=props.getProperty('V24_CLINIC_USER_'+clinic);
  if(name){
    var direct=readUser25_(props,name);
    if(direct&&direct.clinic===clinic)return name;
  }
  var all=props.getProperties()||{};
  for(var k in all){
    if(k.indexOf('V24_USER_')!==0)continue;
    var uname=k.slice('V24_USER_'.length);
    var item=readUser25_(props,uname);
    if(item&&item.clinic===clinic)return uname;
  }
  return '';
}
function removeCustomUsers25_(props,clinic){
  var all=props.getProperties()||{};
  for(var k in all){
    if(k.indexOf('V24_USER_')!==0)continue;
    var uname=k.slice('V24_USER_'.length);
    var item=readUser25_(props,uname);
    if(item&&item.clinic===clinic)props.deleteProperty(k);
  }
  props.deleteProperty('V24_CLINIC_USER_'+clinic);
}
function account24_(id){
  var p=PropertiesService.getScriptProperties();
  if(id===OWNER_USER25_){
    var pw=p.getProperty('V24_OWNER_PASSWORD');
    return pw&&pw.length>=1?{user:id,role:'owner',clinic:null,hash:digest24_(pw)}:null;
  }
  if(id.slice(0,7)==='clinic_'){
    var clinicId=id.slice(7);
    if(!scope24_(clinicId))return null;
    /* 커스텀 아이디로 바뀐 병원은 기존 clinic_<id> 아이디를 더 이상 쓸 수 없다 */
    if(customUsername25_(p,clinicId))return null;
    var legacyHash=p.getProperty('V24_ACCOUNT_'+clinicId);
    return legacyHash?{user:id,role:'clinic',clinic:clinicId,hash:legacyHash}:null;
  }
  if(usernameError25_(id))return null;
  var item=readUser25_(p,id);
  if(!item)return null;
  if(customUsername25_(p,item.clinic)!==id)return null;
  return {user:id,role:'clinic',clinic:item.clinic,hash:item.hash};
}
function session24_(token){
  if(typeof token!=='string'||!/^[a-f0-9]{64}$/.test(token))return null;
  var saved=CacheService.getScriptCache().get('session.'+token);
  if(!saved)return null;
  var item=JSON.parse(saved),user=account24_(item.user);
  return user && item.expires>Date.now() && item.rev===digest24_(user.hash)?user:null;
}
function login24_(b){
  var id=String(b.username||'').trim().toLowerCase();
  if(id.length>40||typeof b.password!=='string'||b.password.length>256)return {error:'INVALID_PASSWORD'};
  var account=account24_(id),cache=CacheService.getScriptCache(),k='attempt.'+digest24_(id);
  var count=Number(cache.get(k)||0);
  if(count>=8)return {error:'RATE'};
  if(!account||!equal24_(account.hash,digest24_(b.password))){
    cache.put(k,String(count+1),60);return {error:'INVALID_PASSWORD'};
  }
  cache.remove(k);
  var token=secret24_(),expires=Date.now()+7200000;
  cache.put('session.'+token,JSON.stringify({user:id,rev:digest24_(account.hash),expires:expires}),7200);
  return {ok:true,user:id,role:account.role,clinic:account.clinic,token:token,expires:expires};
}
/* ---------------- V25 사진 업로드 프록시 (PHOTO_WEBAPP_URL / PHOTO_UPLOAD_KEY) ----------------
   PhotoDrive.gs 요청 스펙: {action:'check'|'upload', key, mime, bytes} → {ok:true, photo} | {error:'AUTH'|'TYPE'|'STORAGE'}.
   사진 키는 서버(스크립트 속성)에만 있고 클라이언트 응답에는 절대 포함하지 않는다. */
function photoConfig25_(){
  var props=PropertiesService.getScriptProperties();
  var url=String(props.getProperty('PHOTO_WEBAPP_URL')||'').trim();
  var key=String(props.getProperty('PHOTO_UPLOAD_KEY')||'').trim();
  var validUrl=/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/.test(url);
  return {url:validUrl?url:'',key:key};
}
function photoFetch25_(cfg,payload){
  try{
    payload.key=cfg.key;
    var res=UrlFetchApp.fetch(cfg.url,{method:'post',contentType:'application/json',payload:JSON.stringify(payload),muteHttpExceptions:true});
    var text='';
    try{text=res.getContentText();}catch(e){}
    try{return JSON.parse(text);}catch(e){return null;}
  }catch(err){return null;}
}
function photoProxyCheck25_(cfg){
  var data=photoFetch25_(cfg,{action:'check'});
  if(data&&data.ok)return {ok:true,connected:true};
  return {ok:false,error:(data&&data.error==='AUTH')?'PHOTO_AUTH':'PHOTO_FAIL'};
}
function photoProxyUpload25_(cfg,b){
  var mime=String(b.mime||b.mimeType||'').trim().toLowerCase();
  var bytes=b.bytes!=null?b.bytes:(b.dataBase64!=null?b.dataBase64:b.data);
  if(typeof bytes!=='string')return {error:'TYPE'};
  bytes=bytes.replace(/^data:image\/[a-z+]+;base64,/i,'').replace(/\s+/g,'');
  if(!/^image\/(png|jpeg|webp)$/.test(mime)||!bytes||bytes.length>11200000||!/^[A-Za-z0-9+/=]+$/.test(bytes))return {error:'TYPE'};
  var data=photoFetch25_(cfg,{action:'upload',mime:mime,bytes:bytes});
  if(data&&data.ok&&typeof data.photo==='string'&&/^[a-f0-9-]{36}\.(png|jpeg|webp)$/.test(data.photo)){
    return {ok:true,photo:data.photo,url:cfg.url+'?photo='+data.photo};
  }
  var err=data&&data.error;
  return {ok:false,error:err==='AUTH'?'PHOTO_AUTH':(err==='TYPE'?'TYPE':(err==='STORAGE'?'STORAGE':'PHOTO_FAIL'))};
}
function doGet(e){
  var p=e.parameter||{};
  // Patient-facing settings are public. No accounts, keys, statistics or consent records.
  if(p.action==='getConfig' && scope24_(p.clinic||'default'))return json_(readConfig_(p.clinic||'default'));
  if(p.action)return json_({ok:false,error:'FORBIDDEN'});
  return json_({ok:true,api:'v25',compat:'v24'});
}
function doPost(e){
  try{
    var b=JSON.parse(e.postData.contents);
    if(!b||typeof b!=='object')return json_({error:'BAD_DATA'});
    if(b.action==='login')return json_(login24_(b));
    if(b.action==='logStat'){
      if(!scope24_(b.clinic))return json_({error:'BAD_CLINIC'});
      return json_(logStat_(b));
    }
    var lock=LockService.getScriptLock();
    if(!lock.tryLock(12000))return json_({error:'BUSY'});
    try{return json_(admin24_(b));}finally{lock.releaseLock();}
  }catch(err){return json_({ok:false,error:'SERVER'});}
}
function admin24_(b){
  var u=session24_(b.token);
  if(!u)return {ok:false,error:'SESSION'};
  var owner=u.role==='owner',clinic=b.clinic,deny={ok:false,error:'FORBIDDEN'};
  if(b.action==='logout'){CacheService.getScriptCache().remove('session.'+b.token);return {ok:true};}
  if(b.action==='listClinics'){
    if(!owner)return {ok:true,clinics:[u.clinic]};
    var sheet=getConfigSheet_(),last=sheet.getLastRow(),names=Object.create(null),ids=['default'];
    var rows=last>1?sheet.getRange(2,1,last-1,2).getValues():[];
    rows.forEach(function(row){
      var id=String(row[0]).trim().toLowerCase();
      if(!scope24_(id))return;
      if(ids.indexOf(id)<0)ids.push(id);
      try{var d=JSON.parse(String(row[1]));if(d && typeof d.clinic==='string')names[id]=d.clinic;}catch(e){}
    });
    return {ok:true,clinics:ids,names:names};
  }
  if(!scope24_(clinic)||(!owner && clinic!==u.clinic))return deny;
  if(b.action==='getStats')return getStats_(b);
  if(b.action==='adminConfig')return readConfig_(clinic);
  if(['accountStatus','setAccount','issue','suspend'].indexOf(b.action)!==-1){
    if(!owner)return deny;
    var props=PropertiesService.getScriptProperties(),key='V24_ACCOUNT_'+clinic;
    var exists=!!findConfigRow_(getConfigSheet_(),clinic);
    var custom=customUsername25_(props,clinic);
    var customItem=custom?readUser25_(props,custom):null;
    var legacyHash=props.getProperty(key)||'';
    var existingUsername=custom||('clinic_'+clinic);
    var existingHash=custom?(customItem&&customItem.hash)||'':legacyHash;
    if(b.action==='accountStatus'){
      return {ok:true,ready:exists,active:custom?!!existingHash:!!legacyHash,username:existingUsername,custom:!!custom};
    }
    if(b.action==='suspend'){
      removeCustomUsers25_(props,clinic);
      props.deleteProperty(key);
      return {ok:true};
    }
    if(!exists)return {error:'SAVE_FIRST'};
    if(b.action==='issue'){
      // Random reissue keeps the clinic's current username (custom or clinic_<id>) and invalidates old sessions.
      var password=secret24_().slice(0,32);
      if(custom){
        props.setProperty('V24_USER_'+custom,JSON.stringify({clinic:clinic,hash:digest24_(password)}));
        props.setProperty('V24_CLINIC_USER_'+clinic,custom);
        props.deleteProperty(key);
        return {ok:true,username:custom,password:password};
      }
      removeCustomUsers25_(props,clinic);
      props.setProperty(key,digest24_(password));
      return {ok:true,username:'clinic_'+clinic,password:password};
    }
    /* setAccount (owner only): set a clinic's admin username and/or password directly.
       - username is normalized to lower case; another clinic's username is rejected (USERNAME_TAKEN).
       - empty password keeps the current password (ID-only change).
       - a custom username replaces and disables the legacy clinic_<id> login.
       - any change to the password hash or username invalidates existing sessions. */
    if(typeof b.username!=='string')return {error:'INVALID_USERNAME'};
    var uname=normUsername25_(b.username);
    var pw=b.password==null?'':b.password;
    if(typeof pw!=='string')return {error:'PASSWORD_REQUIRED'};
    if(pw.length>256)return {error:'PASSWORD_TOO_LONG'};
    var sameAsCurrent=uname===existingUsername;
    if(!sameAsCurrent){
      var bad=usernameError25_(uname);
      if(bad)return {error:bad};
      var taken=readUser25_(props,uname);
      if(taken&&taken.clinic!==clinic)return {error:'USERNAME_TAKEN'};
    }
    if(!pw&&!existingHash)return {error:'PASSWORD_REQUIRED'};
    if(!pw&&sameAsCurrent)return {error:'NO_CHANGE'};
    var newHash=pw?digest24_(pw):existingHash;
    if(!sameAsCurrent){
      removeCustomUsers25_(props,clinic);
      props.deleteProperty(key);
      props.setProperty('V24_USER_'+uname,JSON.stringify({clinic:clinic,hash:newHash}));
      props.setProperty('V24_CLINIC_USER_'+clinic,uname);
      return {ok:true,username:uname,changed:true,passwordChanged:!!pw};
    }
    if(custom){
      props.setProperty('V24_USER_'+uname,JSON.stringify({clinic:clinic,hash:newHash}));
      props.setProperty('V24_CLINIC_USER_'+clinic,uname);
      return {ok:true,username:uname,changed:false,passwordChanged:!!pw};
    }
    props.setProperty(key,newHash);
    return {ok:true,username:uname,changed:false,passwordChanged:!!pw};
  }
  if(b.action==='photoProxyStatus'||b.action==='photoProxyCheck'||b.action==='photoProxyUpload'){
    // 세션·병원 범위 검증은 위에서 끝났다(병원 계정은 자기 병원 clinic만, owner는 전체).
    var photo=photoConfig25_();
    if(b.action==='photoProxyStatus')return {ok:true,configured:!!(photo.url&&photo.key),url:photo.url};
    if(!photo.url||!photo.key)return {ok:false,error:'PHOTO_NOT_CONFIGURED'};
    if(b.action==='photoProxyCheck')return photoProxyCheck25_(photo);
    return photoProxyUpload25_(photo,b);
  }
  if(b.action!=='saveConfig')return deny;
  var data=b.data;
  if(!data || typeof data.clinic!=='string'||!data.clinic.trim()||data.clinic.length>40 ||
    !Array.isArray(data.packages)||!Array.isArray(data.courses)||!data.courses.length||
    !Array.isArray(data.products)||JSON.stringify(data).length>49000)return {error:'BAD_DATA'};
  var sh=getConfigSheet_(),row=findConfigRow_(sh,clinic);
  if(!row&&!owner)return deny;
  var version=row?(Number(sh.getRange(row,4).getValue())||0)+1:1;
  if(!row)row=sh.getLastRow()+1;
  var updatedAt=nowKst_();
  sh.getRange(row,1,1,2).setNumberFormat('@');
  sh.getRange(row,1,1,4).setValues([[clinic,JSON.stringify(data),updatedAt,version]]);
  SpreadsheetApp.flush();
  return {ok:true,clinic:clinic,version:version,updatedAt:updatedAt};
}
