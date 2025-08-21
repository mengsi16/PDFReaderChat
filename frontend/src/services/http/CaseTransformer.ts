/**
 * Case转换器 - camelCase与snake_case互转
 * 支持递归转换，忽略二进制数据和循环引用
 */

export class CaseTransformer {
  private seen = new WeakSet()

  /**
   * 转换为snake_case
   */
  toSnake<T>(data: T): any {
    this.seen = new WeakSet()
    return this.transformKeys(data, this.toSnakeCase.bind(this))
  }

  /**
   * 转换为camelCase
   */
  toCamel<T>(data: T): any {
    this.seen = new WeakSet()
    return this.transformKeys(data, this.toCamelCase.bind(this))
  }

  /**
   * 字符串转snake_case
   */
  toSnakeCase(str: string): string {
    return str.replace(/[A-Z]/g, (match, offset) => {
      return (offset > 0 ? '_' : '') + match.toLowerCase()
    })
  }

  /**
   * 字符串转camelCase
   */
  toCamelCase(str: string): string {
    return str.replace(/_([a-z])/g, (_, char) => char.toUpperCase())
  }

  /**
   * 递归转换对象键名
   */
  private transformKeys(data: any, transformer: (key: string) => string): any {
    // 处理null、undefined、基本类型
    if (data === null || data === undefined || typeof data !== 'object') {
      return data
    }

    // 防止循环引用
    if (this.seen.has(data)) {
      return data
    }
    this.seen.add(data)

    // 处理特殊对象类型
    if (data instanceof Date || data instanceof RegExp || data instanceof FormData || data instanceof Blob) {
      return data
    }

    // 处理数组
    if (Array.isArray(data)) {
      return data.map(item => this.transformKeys(item, transformer))
    }

    // 处理普通对象
    const result: any = {}
    for (const [key, value] of Object.entries(data)) {
      const transformedKey = transformer(key)
      result[transformedKey] = this.transformKeys(value, transformer)
    }

    return result
  }
}

// 默认实例
export const caseTransformer = new CaseTransformer()