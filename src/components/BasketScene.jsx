/** Decorative CSS sculpture; no canvas, timers or API requests. */
export default function BasketScene() {
  return (
    <div className="basket-scene" aria-hidden="true">
      <div className="basket-orbit" />
      <div className="basket-sculpture">
        <div className="basket-handle" />
        <div className="basket-body"><i /><i /><i /><i /></div>
        <div className="basket-shadow" />
      </div>
    </div>
  )
}
