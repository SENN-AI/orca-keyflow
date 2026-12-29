// Optional local Orca desktop bridge. Only select options on a brand-new, empty Kimi chat.
// Use Orca's installed client and its normal operation envelope. Never open account files.
'use strict'
const {createHash, randomUUID} = require('node:crypto')
const fs = require('node:fs')
const path = require('node:path')
const [mode, sessionId] = process.argv.slice(2)
let stage='initialize'
function check(ok) { if (!ok) throw new Error('unconfirmed') }

async function run() {
  check(/^[a-f0-9-]{36}$/i.test(sessionId))
  const input = JSON.parse(fs.readFileSync(0, 'utf8'))
  const cli = process.env.ORCA_CLI_COMMAND
  check(cli && path.isAbsolute(cli))
  const runtime = path.resolve(path.dirname(fs.realpathSync(cli)), '../app.asar.unpacked/out/cli/runtime/client.js')
  const {RuntimeClient} = require(runtime)
  const client = new RuntimeClient(undefined, 20000)
  check(!client.isRemote)
  const call = async (name, args) => (await client.call(name, args)).result
  stage='inspect'
  const session = await call('agent.read', {id:sessionId, limit:1})
  check(session.agent === 'kimi' && session.kind === 'chat' && session.orcaSessionId === sessionId)
  async function history() {
    const h = await call('agentSession.history', {sessionId, direction:'tail', limit:100})
    check(h.ok && h.page.sessionId === sessionId && !h.page.working && !h.page.queuedMessages?.length)
    return h
  }
  if (mode === 'result') {
    stage='verify_turn'
    const {page, providerSession} = await history()
    const turn = page.latestTurn
    const submissions = page.submissions
    check(submissions.length === 1 && !page.hasOlder && !page.hasNewer)
    const s = submissions[0]
    check(s.clientMessageId === input.operationId && s.dispatchState === 'accepted')
    // Some Kimi builds omit the default model on an accepted submission.
    // In that case Python requires a matching, single-turn provider usage record.
    check((s.options.model == null || s.options.model === input.model) && s.options.effort === input.effort)
    const blocks = page.items.filter(i => i.turnScope?.turnItemId === turn.itemId &&
      i.body?.role === 'assistant').flatMap(i => i.body.blocks).filter(b => b.type === 'text')
    const answer = blocks.map(b => b.text).join('\n').trim()
    check(answer)
    return {answer, model:s.options.model ?? null, effort:s.options.effort, providerSession:providerSession?.id}
  }
  check(mode === 'send' && !session.entries.length && typeof input.text === 'string' && input.text.trim())
  async function fence() {
    const {page} = await history()
    check(!page.latestTurn && !page.submissions.length && Number.isInteger(page.fence) && page.fence > 0)
    return page.fence
  }
  async function set(key,value) {
    const method = 'agentSession.setOption'
    const expectedRuntimeFence = await fence()
    const envelope = {sessionId, expectedRuntimeFence,
      clientOperationId:Date.now()+'-'+randomUUID().replaceAll('-',''),
      payloadFingerprint:createHash('sha256').update(JSON.stringify({fields:{key,value},method,sessionId})).digest('hex')}
    check((await call(method,{envelope,key,value})).ok)
  }
  const options = () => call('agentSession.options', {sessionId})
  stage="select"
  // Capability metadata can lag the empty chat. Only re-read options, never repeat a send.
  async function ready(test) {
    const end = Date.now()+20000
    do {
      await fence()
      const value = await options()
      if (await test(value)) return value
      await new Promise(resolve=>setTimeout(resolve,200))
    } while (Date.now()<end)
    throw new Error('not_ready')
  }
  // The catalog can be present before Kimi has bound its provider session.
  // Early setOption acknowledgements in that window may be overwritten.
  const initial = await ready(async v=>v.models?.length>0 && !v.sessionNeverStarted &&
    Boolean((await history()).providerSession?.id))
  check(initial.models.some(m => m.id === input.model))
  const selected = v=>v.current?.model === input.model && v.current.effort === input.effort &&
    v.current.confirmed?.includes('model')
  // The provider may publish its initial defaults after acknowledging a local
  // option. Reconcile only those options, bounded, with a fresh idle fence.
  let current
  for (let attempt=0;attempt<3;attempt++) {
    stage='select_model'
    const before = await options()
    if (before.current.model !== input.model || !before.current.confirmed?.includes('model')) {
      await set('model',input.model)
    }
    const updated = await options()
    check(updated.models.find(m=>m.id===input.model)?.efforts?.some(e=>e.value===input.effort))
    stage='select_effort'
    await set('effort',input.effort)
    const value = await options()
    if (selected(value)) {
      await new Promise(resolve=>setTimeout(resolve,350))
      await fence()
      const stable = await options()
      if (selected(stable)) {
        current=stable.current
        break
      }
    }
    await new Promise(resolve=>setTimeout(resolve,500))
  }
  stage='confirm_options'
  check(current)
  check(current.model === input.model && current.effort === input.effort &&
    current.confirmed?.includes('model'))
  await fence()
  stage='send'
  const sent = await call('agent.send',{id:'orca_session_id:'+sessionId,text:input.text})
  stage='confirm_receipt'
  const r = sent.receipt
  check(sent.status === 'accepted' && r.orcaSessionId === sessionId && r.chat.sessionId === sessionId &&
    r.requestId && r.chat.operationId)
  return {requestId:r.requestId, operationId:r.chat.operationId, model:current.model,effort:current.effort}
}
run().then(value => console.log(JSON.stringify(value))).catch(err => {
  const code=typeof err.code==='string' && /^[a-z_]{1,50}$/.test(err.code) ? err.code : 'not_verified'
  console.log(JSON.stringify({stage, code}))
  process.exitCode=2
})
