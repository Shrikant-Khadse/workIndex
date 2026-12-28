import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { useLocation } from "react-router-dom";
import "../../styles/workindex-motion.css";

export default function ChartMotion() {
    const tip = useRef<HTMLDivElement>(null);
    const { pathname } = useLocation();
    useEffect(() => {
        const bubble = tip.current!;
        let active: HTMLElement | null = null;
        let related: HTMLElement[] = [];
        const target = (node: EventTarget | null) =>
            node instanceof Element ? node.closest<HTMLElement>("[data-readout]") : null;
        function hide() {
            active?.classList.remove("wi-current");
            related.forEach(el => el.classList.remove("wi-muted"));
            related = [];
            active = null;
            bubble.hidden = true;
        }
        function show(el: HTMLElement | null) {
            if (el === active) return;
            hide();
            if (!el) return;
            active = el;
            const key = el.dataset.mode ? "mode" : el.dataset.stage ? "stage" : null;
            if (key) {
                const panel = el.closest(".dash-panel");
                related = Array.from(panel?.querySelectorAll<HTMLElement>("[data-"+key+"]") ?? [])
                    .filter(item => item.dataset[key] !== el.dataset[key]);
                related.forEach(item => item.classList.add("wi-muted"));
            }
            el.classList.add("wi-current");
            bubble.textContent = el.dataset.readout ?? "";
            bubble.hidden = false;
            const rect = el.getBoundingClientRect();
            const x = rect.left + (rect.width - bubble.offsetWidth) / 2;
            const y = rect.top - bubble.offsetHeight - 9;
            bubble.style.left = Math.max(8, Math.min(x, innerWidth - bubble.offsetWidth - 8)) + "px";
            bubble.style.top = (y < 8 ? rect.bottom + 8 : y) + "px";
        }
        function enter(e: Event) { show(target(e.target)); }
        function over(e: PointerEvent) { if (e.pointerType !== "touch") enter(e); }
        function leave(e: PointerEvent) {
            if (e.pointerType !== "touch" && active && target(e.relatedTarget) !== active) hide();
        }
        function escape(e: KeyboardEvent) { if (e.key === "Escape") hide(); }
        const observer = new MutationObserver(() => {
            if (active && (!active.isConnected || active.dataset.readout !== bubble.textContent)) hide();
        });
        const root = document.querySelector(".workspace-content");
        if (root) observer.observe(root, {subtree:true, childList:true, attributes:true, attributeFilter:["data-readout"]});
        const controller = new AbortController();
        const opts = {signal:controller.signal, capture:true};
        document.addEventListener("pointerover", over, opts);
        document.addEventListener("pointerout", leave, opts);
        document.addEventListener("pointerdown", enter, opts);
        document.addEventListener("focusin", enter, opts);
        document.addEventListener("focusout", hide, opts);
        document.addEventListener("keydown", escape, opts);
        window.addEventListener("scroll", hide, opts);
        window.addEventListener("resize", hide, opts);
        window.addEventListener("blur", hide, opts);
        return () => { controller.abort(); observer.disconnect(); hide(); };
    }, [pathname]);
    return createPortal(<div hidden ref={tip} className="wi-tooltip" aria-hidden="true"/>,document.body);
}
