// QuantFlow AI Phase 0 read-only MT5 scaffold.
// No orders, no WebRequest calls, no automated trading.
#property strict
#property version "0.10"
#property description "QuantFlow AI Phase 0 — read-only market terminal scaffold"

input bool InpEnableExecution = false;

int OnInit()
{
   if(InpEnableExecution)
   {
      Print("QuantFlow safety: execution is not implemented and cannot be enabled.");
      return(INIT_PARAMETERS_INCORRECT);
   }
   Print("QuantFlow AI initialized in read-only research mode.");
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   Comment("");
}

void OnTick()
{
   if(InpEnableExecution)
      return;
   MqlTick tick;
   if(SymbolInfoTick(_Symbol, tick))
      Comment("QuantFlow AI | RESEARCH ONLY | ", _Symbol,
              "\nBid: ", DoubleToString(tick.bid, _Digits),
              "\nAsk: ", DoubleToString(tick.ask, _Digits),
              "\nExecution: DISABLED");
}
