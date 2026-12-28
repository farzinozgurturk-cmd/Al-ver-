/**
 * Al ver v1.9 — in-memory paper broker.
 * Simulates fills only; it has no live exchange/broker credentials or order API.
 */
export interface PaperOrder { id:string; symbol:string; side:"BUY"|"SELL"; quantity:number; limitPrice?:number; createdAt:number; }
export interface PaperFill { orderId:string; symbol:string; side:"BUY"|"SELL"; quantity:number; price:number; fee:number; filledAt:number; }
export interface PaperPosition { symbol:string; quantity:number; averageEntry:number; realizedPnl:number; fees:number; updatedAt:number; }
export class PaperBroker {
  private orders=new Map<string,PaperOrder>();
  private fills:PaperFill[]=[];
  private positions=new Map<string,PaperPosition>();
  constructor(private readonly feeRate=0.0005, private readonly slippageBps=2) {
    if (!Number.isFinite(feeRate)||feeRate<0||!Number.isFinite(slippageBps)||slippageBps<0) throw new Error("Invalid paper execution costs");
  }
  submit(order:PaperOrder, marketPrice:number):PaperFill {
    if (!order.id.trim()||!order.symbol.trim()||!Number.isFinite(order.quantity)||order.quantity<=0||
      !Number.isFinite(marketPrice)||marketPrice<=0||!Number.isFinite(order.createdAt)) throw new Error("Invalid paper order");
    if (this.orders.has(order.id)) throw new Error("Duplicate paper order id");
    if (order.limitPrice!==undefined && ((order.side==="BUY"&&marketPrice>order.limitPrice)||(order.side==="SELL"&&marketPrice<order.limitPrice)))
      throw new Error("Paper limit order is not marketable at the supplied price");
    const slip=this.slippageBps/10000;
    const price=marketPrice*(order.side==="BUY"?1+slip:1-slip);
    const fee=price*order.quantity*this.feeRate;
    const fill={orderId:order.id,symbol:order.symbol,side:order.side,quantity:order.quantity,price,fee,filledAt:order.createdAt};
    this.orders.set(order.id,{...order}); this.fills.push(fill);
    const old=this.positions.get(order.symbol)??{symbol:order.symbol,quantity:0,averageEntry:0,realizedPnl:0,fees:0,updatedAt:order.createdAt};
    const signed=order.side==="BUY"?order.quantity:-order.quantity;
    const newQty=old.quantity+signed;
    let realized=old.realizedPnl;
    if(old.quantity!==0&&Math.sign(old.quantity)!==Math.sign(signed)){
      const closed=Math.min(Math.abs(old.quantity),order.quantity);
      realized+=closed*(price-old.averageEntry)*Math.sign(old.quantity);
    }
    const avg=newQty===0?0:Math.sign(old.quantity)===Math.sign(signed)||old.quantity===0
      ? (Math.abs(old.quantity)*old.averageEntry+order.quantity*price)/(Math.abs(old.quantity)+order.quantity)
      : Math.abs(newQty)>Math.abs(old.quantity)?price:old.averageEntry;
    this.positions.set(order.symbol,{symbol:order.symbol,quantity:newQty,averageEntry:avg,realizedPnl:realized,fees:old.fees+fee,updatedAt:order.createdAt});
    return fill;
  }
  getPosition(symbol:string):PaperPosition|undefined { const p=this.positions.get(symbol); return p?{...p}:undefined; }
  getFills():PaperFill[] { return this.fills.map(f=>({...f})); }
  getOpenPositions():PaperPosition[] { return [...this.positions.values()].filter(p=>p.quantity!==0).map(p=>({...p})); }
}
