document.querySelectorAll('.show-password').forEach(button=>{
 const input=button.parentElement.querySelector('input');
 button.addEventListener('click',()=>{const show=input.type==='password';input.type=show?'text':'password';button.textContent=show?'Hide':'Show';button.setAttribute('aria-pressed',String(show))});
});
