/* 수액 AI 사전 상담 — 원격 동기화 설정 (v14)
 *
 * 아랫줄 syncUrl 에 구글 Apps Script 웹앱(/exec) 주소를 붙여넣으면
 *   · 환자 화면(index.html)은 페이지를 열 때 시트의 최신 설정을 받아오고(오프라인이면 이 기기 캐시로 동작)
 *   · 관리자 화면(admin.html)의 「원격 저장 (전체 기기 반영)」이 켜집니다.
 * 비워 두면 이 태블릿의 localStorage(없으면 기본 시드)만으로 100% 동작합니다.
 *
 * 비밀번호는 여기에 절대 쓰지 않습니다 — Apps Script 프로젝트 속성 ADMIN_PASSWORD 에만 둡니다. */
window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/AKfycbx9Abxg-aam9eYDFyaXnuIA_zmHwh9d9CD3oZEqrlbE69-rIFTNyozv47MwIswuq4ngOw/exec' };
