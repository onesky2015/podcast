```typescript
export default [
  // 公开路由（无需登录）
  {
    path: '/user',
    layout: false,
    routes: [
      { 
        path: '/user/login', 
        component: './User/Login',
        name: '登录'
      },
    ],
  },
  
  // 受保护路由（需要登录）
  {
    path: '/',
    component: '../layouts/BasicLayout',
    routes: [
      { 
        path: '/', 
        redirect: '/podcast/generate' 
      },
      { 
        path: '/dashboard', 
        component: './Dashboard',
        name: '仪表板'
      },
      { 
        path: '/podcast',
        name: '播客管理',
        routes: [
          { 
            path: '/podcast/generate', 
            component: './Podcast/Generate',
            name: '生成播客'
          },
          { 
            path: '/podcast/list', 
            component: './Podcast/List',
            name: '任务列表'
          },
          { 
            path: '/podcast/result/:id', 
            component: './Podcast/Result',
            name: '查看结果'
          },
        ],
      },
      { 
        path: '/settings', 
        component: './Settings',
        name: '设置'
      },
    ],
  },
];
```
