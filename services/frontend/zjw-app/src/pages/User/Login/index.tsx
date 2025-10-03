import React, { useState } from 'react';
import { 
  Form, 
  Input, 
  Button, 
  Checkbox, 
  Card,
  message,
  Tabs,
  Space,
  Divider
} from 'antd';
import { 
  UserOutlined, 
  LockOutlined, 
  MailOutlined,
  LoginOutlined,
  UserAddOutlined
} from '@ant-design/icons';
import { login, register } from '@/services/auth';
import { history } from 'umi';
import styles from './index.module.css';

const { TabPane } = Tabs;

const Login: React.FC = () => {
  const [loginLoading, setLoginLoading] = useState(false);
  const [registerLoading, setRegisterLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('login');

  // 登录处理
  const handleLogin = async (values: API.LoginParams) => {
    setLoginLoading(true);
    try {
      const response = await login(values);
      
      // 保存Token
      localStorage.setItem('access_token', response.access_token);
      localStorage.setItem('refresh_token', response.refresh_token);
      
      message.success('登录成功！');
      
      // 跳转到首页
      setTimeout(() => {
        history.push('/');
      }, 500);
    } catch (error: any) {
      message.error(error.message || '登录失败，请检查邮箱和密码');
    } finally {
      setLoginLoading(false);
    }
  };

  // 注册处理
  const handleRegister = async (values: any) => {
    // 验证密码确认
    if (values.password !== values.confirmPassword) {
      message.error('两次输入的密码不一致');
      return;
    }

    setRegisterLoading(true);
    try {
      await register({
        email: values.email,
        password: values.password,
      });
      
      message.success('注册成功！请登录');
      
      // 切换到登录标签
      setActiveTab('login');
    } catch (error: any) {
      message.error(error.message || '注册失败，请重试');
    } finally {
      setRegisterLoading(false);
    }
  };

  return (
    <div className={styles.container}>
      <div className={styles.content}>
        <div className={styles.top}>
          <div className={styles.header}>
            <img 
              alt="logo" 
              className={styles.logo} 
              src="/logo.svg"
            />
            <span className={styles.title}>AI播客生成平台</span>
          </div>
          <div className={styles.desc}>
            专业的AI驱动播客生成解决方案
          </div>
        </div>

        <Card className={styles.card}>
          <Tabs 
            activeKey={activeTab} 
            onChange={setActiveTab}
            centered
            size="large"
          >
            {/* 登录标签 */}
            <TabPane
              tab={
                <span>
                  <LoginOutlined />
                  登录
                </span>
              }
              key="login"
            >
              <Form
                name="login"
                onFinish={handleLogin}
                autoComplete="off"
                size="large"
              >
                <Form.Item
                  name="email"
                  rules={[
                    { required: true, message: '请输入邮箱' },
                    { type: 'email', message: '请输入有效的邮箱地址' },
                  ]}
                >
                  <Input 
                    prefix={<MailOutlined />} 
                    placeholder="邮箱"
                  />
                </Form.Item>

                <Form.Item
                  name="password"
                  rules={[
                    { required: true, message: '请输入密码' },
                    { min: 6, message: '密码至少6个字符' },
                  ]}
                >
                  <Input.Password 
                    prefix={<LockOutlined />} 
                    placeholder="密码"
                  />
                </Form.Item>

                <Form.Item>
                  <Form.Item name="remember" valuePropName="checked" noStyle>
                    <Checkbox>记住我</Checkbox>
                  </Form.Item>
                  <a className={styles.forgot} href="#" onClick={(e) => {
                    e.preventDefault();
                    message.info('请联系管理员重置密码');
                  }}>
                    忘记密码
                  </a>
                </Form.Item>

                <Form.Item>
                  <Button 
                    type="primary" 
                    htmlType="submit" 
                    block
                    loading={loginLoading}
                    icon={<LoginOutlined />}
                  >
                    登录
                  </Button>
                </Form.Item>
              </Form>
            </TabPane>

            {/* 注册标签 */}
            <TabPane
              tab={
                <span>
                  <UserAddOutlined />
                  注册
                </span>
              }
              key="register"
            >
              <Form
                name="register"
                onFinish={handleRegister}
                autoComplete="off"
                size="large"
              >
                <Form.Item
                  name="email"
                  rules={[
                    { required: true, message: '请输入邮箱' },
                    { type: 'email', message: '请输入有效的邮箱地址' },
                  ]}
                >
                  <Input 
                    prefix={<MailOutlined />} 
                    placeholder="邮箱"
                  />
                </Form.Item>

                <Form.Item
                  name="password"
                  rules={[
                    { required: true, message: '请输入密码' },
                    { min: 6, message: '密码至少6个字符' },
                  ]}
                >
                  <Input.Password 
                    prefix={<LockOutlined />} 
                    placeholder="密码（至少6个字符）"
                  />
                </Form.Item>

                <Form.Item
                  name="confirmPassword"
                  dependencies={['password']}
                  rules={[
                    { required: true, message: '请确认密码' },
                    ({ getFieldValue }) => ({
                      validator(_, value) {
                        if (!value || getFieldValue('password') === value) {
                          return Promise.resolve();
                        }
                        return Promise.reject(new Error('两次输入的密码不一致'));
                      },
                    }),
                  ]}
                >
                  <Input.Password 
                    prefix={<LockOutlined />} 
                    placeholder="确认密码"
                  />
                </Form.Item>

                <Form.Item
                  name="agreement"
                  valuePropName="checked"
                  rules={[
                    {
                      validator: (_, value) =>
                        value ? Promise.resolve() : Promise.reject(new Error('请同意用户协议')),
                    },
                  ]}
                >
                  <Checkbox>
                    我已阅读并同意 <a href="#">用户协议</a> 和 <a href="#">隐私政策</a>
                  </Checkbox>
                </Form.Item>

                <Form.Item>
                  <Button 
                    type="primary" 
                    htmlType="submit" 
                    block
                    loading={registerLoading}
                    icon={<UserAddOutlined />}
                  >
                    注册
                  </Button>
                </Form.Item>
              </Form>
            </TabPane>
          </Tabs>

          <Divider plain>或</Divider>

          <div className={styles.other}>
            <Space size="large">
              <span className={styles.tip}>
                体验Demo？使用测试账号：demo@example.com / demo123
              </span>
            </Space>
          </div>
        </Card>

        <div className={styles.footer}>
          <div className={styles.links}>
            <a href="#">帮助</a>
            <a href="#">隐私</a>
            <a href="#">条款</a>
          </div>
          <div className={styles.copyright}>
            Copyright © 2025 AI播客生成平台
          </div>
        </div>
      </div>
    </div>
  );
};

export default Login;
