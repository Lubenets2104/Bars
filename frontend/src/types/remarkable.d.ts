declare module 'remarkable' {
  export type RemarkableOptions = {
    breaks?: boolean
    html?: boolean
    linkify?: boolean
    typographer?: boolean
  }

  export class Remarkable {
    constructor(preset?: string | RemarkableOptions, options?: RemarkableOptions)
    render(markdown: string): string
  }
}
