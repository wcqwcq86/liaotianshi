document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded');
    
    // 只添加必要的DOM元素引用
    const loginTab = document.getElementById('login-tab');
    const registerTab = document.getElementById('register-tab');
    
    console.log('loginTab:', loginTab);
    console.log('registerTab:', registerTab);
    
    // 只添加基本的事件监听器，确保都有检查
    if (loginTab) {
        loginTab.addEventListener('click', function() {
            console.log('Login tab clicked');
        });
    }
    
    if (registerTab) {
        registerTab.addEventListener('click', function() {
            console.log('Register tab clicked');
        });
    }
    
    console.log('Script loaded');
});