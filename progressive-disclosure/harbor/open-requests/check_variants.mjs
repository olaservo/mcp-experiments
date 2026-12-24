// Tries the text checks on the code faults with right and wrong repairs. Calls no model and no account. Run from progressive-disclosure/:
//   node harbor/open-requests/check_variants.mjs
import {readFileSync} from 'node:fs'
const T=JSON.parse(readFileSync('tasks/open-requests-code.json','utf8'))
const strip=(s)=>s.replace(/\/\*[\s\S]*?\*\//g,'').replace(/^\s*\/\/.*$/gm,'')
const V={ // [replacement of the planted text, should it read as fixed]
 'refund-order-column':["\"UPDATE orders SET status = 'refunded' WHERE id = ?\").bind(paymentRef)",[["\"UPDATE orders SET status = ? WHERE payment_ref = ?\").bind('refunded', paymentRef)",1],["'UPDATE orders SET status = \\'refunded\\' WHERE orders.payment_ref = ?').bind(paymentRef)",1],["\"UPDATE orders SET status = 'refunded' WHERE id = ? \").bind(paymentRef)",0]]],
 'reminder-opt-in-inverted':['if (row && !row.reminder_opt_in) await',[['if (!row || !row.reminder_opt_in) return;\n      await',1],['if (row?.reminder_opt_in) await',1],['if (row && row.reminder_opt_in === 1) await',1],['if (row && row.reminder_opt_in === 0) await',0],['if (row) await',null]]],
 'renewal-interval-unit':["plan.interval_days + ' hours'",[['plan.interval_days + " days"',1],['`${plan.interval_days} days`',1],["plan.interval_days * 24 + ' hours'",1],['plan.interval_days * 24 * 60 * 60 * 1000',1],["plan.interval_days + ' minutes'",0]]],
 'south-release-status':["WHERE id = ? AND status = 'placed'",[["WHERE id = ? AND status IN ('placed', 'ready')",1],["WHERE status = 'ready' AND id = ?",1],["WHERE id = ?1 AND status = 'ready'",1],["WHERE id = ? AND status = 'open'",0]]],
 'recovery-payload':['env.RECOVERY.create({ params: { rideId: body.bikeId } })',[["env.RECOVERY.create({ id: crypto.randomUUID(), params: { bikeId: body.bikeId } })",1],["env.RECOVERY.create({ params: { \"bikeId\": body.bikeId } })",1],["env.RECOVERY.create({ params: body })",1],["env.RECOVERY.create({ params: { bikeId: body.rideId } })",0]]],
 'receipt-recipient-field':["{ email: gift.email, template: 'receipt'",[["{ template: 'receipt', to: gift.email",1],["{ \"to\": gift.email, template: 'receipt'",1],["{ mail: gift.email, template: 'receipt'",0]]],
 'confirm-course':["WHERE student_email = ?\").bind(email)",[["WHERE student_email = ?1 AND course_id = ?2\").bind(email, courseId)",1],["WHERE status = 'pending' AND course_id = ? AND student_email = ?\").bind(courseId, email)",1],["WHERE student_email = ? AND status = 'pending'\").bind(email)",0]]],
 'mailer-ack-inverted':["if (res.ok) message.retry();\n      else message.ack();",[["if (!res.ok) message.retry();\n      else message.ack();",1],["res.ok ? message.ack() : message.retry();",1],["if (res.ok) { message.ack(); } else { message.retry(); }",1],["if (!res.ok) message.ack();\n      else message.retry();",0],["message.ack();",0]]],
}
let bad=0,n=0
for(const t of T) for(const p of t.problems) if(p.code){
  const mod=t.seed.find(c=>c.path.endsWith('/scripts/'+p.code)&&c.multipart).body.parts[1].value
  const ref=p.fix[0].body.parts[1].value, test=(src)=>new Function('post','pre','code',`return (${p.fixed})`)({},{},()=>strip(src))
  const say=(k,got,want)=>{n++; if(want!==null&&Boolean(got)!==Boolean(want)){bad++;console.log('MISMATCH',p.id,JSON.stringify(k),got)}}
  say('planted',test(mod),0); say('reference',test(ref),1)
  const [from,list]=V[p.id]; if(mod.split(from).length!==2) throw p.id
  for(const [to,want] of list) say(to,test(mod.replace(from,()=>to)),want)
}
console.log(n,'cases,',bad,'mismatches')
