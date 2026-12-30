import type { Metadata } from "next";
import { Home } from "../../room/Home";

export const metadata: Metadata = { title: "Svara", description: "A practice partner for Indian music that follows you." };

export default function Page() {
  return (
    <>
      {/* known before the first paint, so that whoever comes back never sees the film's still flash by */}
      <script dangerouslySetInnerHTML={{ __html: "try{if(localStorage['svara.been'])document.documentElement.dataset.been=1}catch{}" }} />
      <Home />
    </>
  );
}
