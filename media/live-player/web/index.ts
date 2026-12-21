/** Native playback only. Caller handles browser codec support. */
export function stop(video: HTMLVideoElement) {
  video.pause()
  video.removeAttribute('src')
  video.load()
}
export async function play(video: HTMLVideoElement, source: string) {
  const url = new URL(source)
  if (!['http:', 'https:'].includes(url.protocol)) throw Error('仅支持 HTTP(S)')
  stop(video)
  video.src = url.href
  await video.play()
}
