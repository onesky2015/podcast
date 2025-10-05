export default {
  antd: {},
  access: {},
  model: {},
  initialState: {},
  request: {},
  layout: {
    title: 'AI播客生成平台',
  },
  // 代理配置
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true,
    },
  },
  routes: [
    // 公开路由（无需登录）
    {
      path: '/user',
      layout: false,
      routes: [
        {
          path: '/user/login',
          component: './User/Login',
          name: '登录',
        },
      ],
    },
    // 受保护路由（需要登录）
    {
      path: '/',
      routes: [
        {
          path: '/',
          redirect: '/podcast/generate',
        },
        {
          name: '首页',
          path: '/home',
          component: './Home',
        },
        {
          name: '播客管理',
          path: '/podcast',
          routes: [
            {
              path: '/podcast/generate',
              component: './Podcast/Generate',
              name: '生成播客',
            },
          ],
        },
        {
          name: '权限演示',
          path: '/access',
          component: './Access',
        },
        {
          name: 'CRUD 示例',
          path: '/table',
          component: './Table',
        },
      ],
    },
  ],
  npmClient: 'pnpm',
};
