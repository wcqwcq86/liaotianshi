document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded');
    
    // 获取所有需要的DOM元素
    const loginTab = document.getElementById('login-tab');
    const registerTab = document.getElementById('register-tab');
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const loginUsernameInput = document.getElementById('login-username');
    const loginPasswordInput = document.getElementById('login-password');
    const loginServerSelect = document.getElementById('server');
    const loginBtn = document.getElementById('login-btn');
    const registerUsernameInput = document.getElementById('register-username');
    const registerPasswordInput = document.getElementById('register-password');
    const registerConfirmPasswordInput = document.getElementById('register-confirm-password');
    const registerNicknameInput = document.getElementById('register-nickname');
    const registerServerSelect = document.getElementById('register-server');
    const registerBtn = document.getElementById('register-btn');
    const errorMessage = document.getElementById('error-message');
    
    console.log('All DOM elements loaded');
    
    // 加载服务器配置
    function loadServerConfig() {
        fetch('config.json')
            .then(response => response.json())
            .then(config => {
                // 清空当前选项
                if (loginServerSelect) loginServerSelect.innerHTML = '';
                if (registerServerSelect) registerServerSelect.innerHTML = '';
                
                // 添加服务器选项到两个下拉框
                config.servers.forEach(server => {
                    const loginOption = document.createElement('option');
                    loginOption.value = server.address || server.url; // 支持address或url字段
                    loginOption.textContent = server.name;
                    if (loginServerSelect) loginServerSelect.appendChild(loginOption);
                    
                    const registerOption = document.createElement('option');
                    registerOption.value = server.address || server.url;
                    registerOption.textContent = server.name;
                    if (registerServerSelect) registerServerSelect.appendChild(registerOption);
                });
            })
            .catch(error => {
                console.error('加载服务器配置失败:', error);
                // 如果配置文件不存在或加载失败，使用默认服务器
                if (loginServerSelect) loginServerSelect.innerHTML = '';
                if (registerServerSelect) registerServerSelect.innerHTML = '';
                
                const loginDefaultOption = document.createElement('option');
                loginDefaultOption.value = 'ws://localhost:8000';
                loginDefaultOption.textContent = '本地服务器 (默认)';
                if (loginServerSelect) loginServerSelect.appendChild(loginDefaultOption);
                
                const registerDefaultOption = document.createElement('option');
                registerDefaultOption.value = 'ws://localhost:8000';
                registerDefaultOption.textContent = '本地服务器 (默认)';
                if (registerServerSelect) registerServerSelect.appendChild(registerDefaultOption);
            });
    }
    
    // 切换表单标签
    function switchTab(tabName) {
        // 移除所有活动状态
        if (loginTab) loginTab.classList.remove('active');
        if (registerTab) registerTab.classList.remove('active');
        if (loginForm) loginForm.classList.remove('active');
        if (registerForm) registerForm.classList.remove('active');
        if (errorMessage) errorMessage.textContent = '';
        
        // 激活选中的标签和表单
        if (tabName === 'login') {
            if (loginTab) loginTab.classList.add('active');
            if (loginForm) loginForm.classList.add('active');
            if (loginUsernameInput) loginUsernameInput.focus();
        } else if (tabName === 'register') {
            if (registerTab) registerTab.classList.add('active');
            if (registerForm) registerForm.classList.add('active');
            if (registerUsernameInput) registerUsernameInput.focus();
        }
    }
    
    // 验证登录表单
    function validateLoginForm() {
        if (!loginUsernameInput || !loginPasswordInput || !loginServerSelect) {
            return false;
        }
        
        const username = loginUsernameInput.value.trim();
        const password = loginPasswordInput.value.trim();
        const serverUrl = loginServerSelect.value;
        
        if (errorMessage) errorMessage.textContent = '';
        
        if (!username) {
            if (errorMessage) errorMessage.textContent = '请输入用户名';
            return false;
        }
        
        if (username.length < 3 || username.length > 20) {
            if (errorMessage) errorMessage.textContent = '用户名长度应为3-20个字符';
            return false;
        }
        
        if (!password) {
            if (errorMessage) errorMessage.textContent = '请输入密码';
            return false;
        }
        
        if (password.length < 6) {
            if (errorMessage) errorMessage.textContent = '密码长度至少为6个字符';
            return false;
        }
        
        if (!serverUrl) {
            if (errorMessage) errorMessage.textContent = '请选择服务器';
            return false;
        }
        
        return true;
    }
    
    // 验证注册表单
    function validateRegisterForm() {
        if (!registerUsernameInput || !registerPasswordInput || !registerConfirmPasswordInput || !registerNicknameInput || !registerServerSelect) {
            return false;
        }
        
        const username = registerUsernameInput.value.trim();
        const password = registerPasswordInput.value.trim();
        const confirmPassword = registerConfirmPasswordInput.value.trim();
        const nickname = registerNicknameInput.value.trim();
        const serverUrl = registerServerSelect.value;
        
        if (errorMessage) errorMessage.textContent = '';
        
        if (!username) {
            if (errorMessage) errorMessage.textContent = '请输入用户名';
            return false;
        }
        
        if (username.length < 3 || username.length > 20) {
            if (errorMessage) errorMessage.textContent = '用户名长度应为3-20个字符';
            return false;
        }
        
        if (!password) {
            if (errorMessage) errorMessage.textContent = '请输入密码';
            return false;
        }
        
        if (password.length < 6) {
            if (errorMessage) errorMessage.textContent = '密码长度至少为6个字符';
            return false;
        }
        
        if (password !== confirmPassword) {
            if (errorMessage) errorMessage.textContent = '两次输入的密码不一致';
            return false;
        }
        
        if (!nickname) {
            if (errorMessage) errorMessage.textContent = '请输入昵称';
            return false;
        }
        
        if (!serverUrl) {
            if (errorMessage) errorMessage.textContent = '请选择服务器';
            return false;
        }
        
        return true;
    }
    
    // 登录处理
    function handleLogin() {
        if (!validateLoginForm()) {
            return;
        }
        
        const username = loginUsernameInput.value.trim();
        const password = loginPasswordInput.value.trim();
        const serverUrl = loginServerSelect.value;
        
        // 创建WebSocket连接
        const ws = new WebSocket(serverUrl);
        
        ws.onopen = function() {
            // 发送登录消息
            ws.send(JSON.stringify({
                type: 'login',
                username: username,
                password: password
            }));
        };
        
        ws.onmessage = function(event) {
            try {
                const data = JSON.parse(event.data);
                
                if (data.type === 'login_success') {
                    // 登录成功，跳转到聊天页面，使用服务器返回的昵称
                    window.location.href = `chatroom.html?username=${encodeURIComponent(username)}&nickname=${encodeURIComponent(data.nickname)}&server=${encodeURIComponent(serverUrl)}`;
                } else if (data.type === 'error') {
                    // 登录失败，显示错误消息
                    if (errorMessage) {
                        errorMessage.textContent = data.message;
                    }
                }
            } catch (error) {
                console.error('解析服务器消息失败:', error);
            }
            ws.close();
        };
        
        ws.onerror = function() {
            if (errorMessage) {
                errorMessage.textContent = '连接服务器失败，请检查服务器地址';
            }
        };
        
        ws.onclose = function() {
            if (errorMessage && !errorMessage.textContent) {
                errorMessage.textContent = '服务器连接已关闭';
            }
        };
    }
    
    // 注册处理
    function handleRegister() {
        if (!validateRegisterForm()) {
            return;
        }
        
        const username = registerUsernameInput.value.trim();
        const password = registerPasswordInput.value.trim();
        const nickname = registerNicknameInput.value.trim();
        const serverUrl = registerServerSelect.value;
        
        // 创建WebSocket连接
        const ws = new WebSocket(serverUrl);
        
        ws.onopen = function() {
            // 发送注册消息
            ws.send(JSON.stringify({
                type: 'register',
                username: username,
                password: password,
                nickname: nickname
            }));
        };
        
        ws.onmessage = function(event) {
            try {
                const data = JSON.parse(event.data);
                
                if (data.type === 'register_success') {
                    // 注册成功，切换到登录表单
                    if (errorMessage) {
                        errorMessage.textContent = data.message;
                        errorMessage.style.color = '#4CAF50'; // 成功消息用绿色
                    }
                    switchTab('login');
                    // 自动填充用户名
                    if (loginUsernameInput) loginUsernameInput.value = username;
                    if (loginPasswordInput) loginPasswordInput.focus();
                } else if (data.type === 'error') {
                    // 注册失败，显示错误消息
                    if (errorMessage) {
                        errorMessage.textContent = data.message;
                        errorMessage.style.color = '#f44336'; // 错误消息用红色
                    }
                }
            } catch (error) {
                console.error('解析服务器消息失败:', error);
            }
            ws.close();
        };
        
        ws.onerror = function() {
            if (errorMessage) {
                errorMessage.textContent = '服务器连接失败，请检查服务器地址';
            }
        };
        
        ws.onclose = function() {
            if (errorMessage && !errorMessage.textContent) {
                errorMessage.textContent = '服务器连接已关闭';
            }
        };
    }
    
    // 事件监听 - 确保元素存在后再添加事件监听器
    if (loginTab) {
        loginTab.addEventListener('click', function() {
            switchTab('login');
        });
    }
    
    if (registerTab) {
        registerTab.addEventListener('click', function() {
            switchTab('register');
        });
    }
    
    if (loginBtn) {
        loginBtn.addEventListener('click', handleLogin);
    }
    
    if (registerBtn) {
        registerBtn.addEventListener('click', handleRegister);
    }
    
    // 按Enter键提交表单
    if (loginUsernameInput) {
        loginUsernameInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                handleLogin();
            }
        });
    }
    
    if (loginPasswordInput) {
        loginPasswordInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                handleLogin();
            }
        });
    }
    
    // 为注册表单元素添加Enter键事件监听器
    if (registerUsernameInput) {
        registerUsernameInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                handleRegister();
            }
        });
    }
    
    if (registerPasswordInput) {
        registerPasswordInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                handleRegister();
            }
        });
    }
    
    if (registerConfirmPasswordInput) {
        registerConfirmPasswordInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                handleRegister();
            }
        });
    }
    
    // 初始化：加载服务器配置并显示登录表单
    loadServerConfig();
    switchTab('login');
    
    console.log('All event listeners added');
});