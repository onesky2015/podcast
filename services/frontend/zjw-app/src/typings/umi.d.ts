// UMI框架类型声明
declare module 'umi' {
  export const history: {
    push: (path: string) => void;
    replace: (path: string) => void;
    go: (n: number) => void;
    goBack: () => void;
  };

  export const Link: any;
  export const useModel: any;
  export const useHistory: any;
  export const useLocation: any;
  export const useParams: any;
}

declare module 'umi-request' {
  export interface RequestOptionsInit {
    method?: string;
    data?: any;
    params?: any;
    headers?: Record<string, string>;
    [key: string]: any;
  }

  export interface ExtendOptions {
    prefix?: string;
    timeout?: number;
    headers?: Record<string, string>;
    errorHandler?: (error: any) => void;
    [key: string]: any;
  }

  export function extend(options: ExtendOptions): <T = any>(
    url: string,
    options?: RequestOptionsInit
  ) => Promise<T>;
}
