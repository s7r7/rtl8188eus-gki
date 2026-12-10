#!/usr/bin/env python3
# Second try_to_del_timer_sync use-after-free path, the one WPS/PixieDust and
# airodump hit: the per-station RX A-MPDU reordering timer
# (recvreorder_ctrl[i].reordering_ctrl_timer).
#
# WPS attacks associate/deauth rapidly, so stations are created and freed
# constantly. rtw_free_stainfo() cancels each reorder timer with del_timer_sync,
# but rtw_reordering_ctrl_timeout_handler() re-arms the SAME timer at its tail
# (under the queue lock) whenever frames are still pending. Its only guard is
# RTW_CANNOT_RUN(), which is false while the driver runs normally -- so on a
# single-station free the handler re-arms after del_timer_sync returns, the
# sta_info (and the embedded timer) is then freed, and the next cancel/fire
# touches freed memory -> panic (same signature: try_to_del_timer_sync ->
# del_timer_sync -> paging request at a freed address).
#
# Fix: gate the re-arm on preorder_ctrl->enable (TRUE only for a live block-ack
# session), and in rtw_free_stainfo() clear enable under the queue lock before
# cancelling. The handler re-arms under that same lock, so once enable is clear
# no further re-arm can slip past the del_timer_sync, and the timer stays
# cancelled when the station memory is freed.
import sys

D = sys.argv[1]

# 1) handler: only re-arm while the reorder session is enabled
recv = D + "/core/rtw_recv.c"
s = open(recv).read()
old_h = (
    "\tif (preorder_ctrl)\n"
    "\t\tpreorder_ctrl->bReorderWaiting = _FALSE;\n"
    "\n"
    "\tif (recv_indicatepkts_in_order(padapter, preorder_ctrl, _TRUE) == _TRUE)\n"
    "\t\t_set_timer(&preorder_ctrl->reordering_ctrl_timer, REORDER_WAIT_TIME);\n"
    "\n"
    "\t_exit_critical_bh(&ppending_recvframe_queue->lock, &irql);\n"
    "\n"
    "}"
)
new_h = (
    "\tif (preorder_ctrl)\n"
    "\t\tpreorder_ctrl->bReorderWaiting = _FALSE;\n"
    "\n"
    "\tif (preorder_ctrl->enable &&\n"
    "\t    recv_indicatepkts_in_order(padapter, preorder_ctrl, _TRUE) == _TRUE)\n"
    "\t\t_set_timer(&preorder_ctrl->reordering_ctrl_timer, REORDER_WAIT_TIME);\n"
    "\n"
    "\t_exit_critical_bh(&ppending_recvframe_queue->lock, &irql);\n"
    "\n"
    "}"
)
if "preorder_ctrl->enable &&\n" in s:
    print("reorder handler: already guarded")
else:
    if s.count(old_h) != 1:
        raise SystemExit(f"reorder handler: expected 1 match, found {s.count(old_h)}")
    s = s.replace(old_h, new_h)
    open(recv, "w").write(s)
    print("reorder handler: re-arm now gated on enable")

# 2) rtw_free_stainfo: clear enable under the queue lock before cancelling
mgt = D + "/core/rtw_sta_mgt.c"
s = open(mgt).read()
old_f = (
    "\t\tpreorder_ctrl = &psta->recvreorder_ctrl[i];\n"
    "\n"
    "\t\t_cancel_timer_ex(&preorder_ctrl->reordering_ctrl_timer);\n"
)
new_f = (
    "\t\tpreorder_ctrl = &psta->recvreorder_ctrl[i];\n"
    "\n"
    "\t\t/* stop the handler re-arming the timer while we free the station */\n"
    "\t\t_enter_critical_bh(&preorder_ctrl->pending_recvframe_queue.lock, &irqL);\n"
    "\t\tpreorder_ctrl->enable = _FALSE;\n"
    "\t\t_exit_critical_bh(&preorder_ctrl->pending_recvframe_queue.lock, &irqL);\n"
    "\t\t_cancel_timer_ex(&preorder_ctrl->reordering_ctrl_timer);\n"
)
if "stop the handler re-arming the timer" in s:
    print("free_stainfo: already guarded")
else:
    if s.count(old_f) != 1:
        raise SystemExit(f"free_stainfo: expected 1 match, found {s.count(old_f)}")
    s = s.replace(old_f, new_f)
    open(mgt, "w").write(s)
    print("free_stainfo: enable cleared under lock before cancel")
