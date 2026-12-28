// Keep the loading screen visible even if a CDN or the network is unavailable.
import('./app-fixed.js').catch(() => {
 const root=document.getElementById('startup-status');
 if(root){root.textContent='Не вдалося завантажити FitMind. Перевір інтернет і спробуй ще раз.';const retry=document.createElement('button');retry.className='primary';retry.textContent='Повторити';retry.addEventListener('click',()=>location.reload());root.after(retry)}
});
