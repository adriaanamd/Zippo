export type VendorLocale = "en" | "fil";

export const VENDOR_LOCALE_KEY = "zippo_vendor_locale";

export const VENDOR_COPY: Record<
  VendorLocale,
  {
    portalTitle: string;
    tabs: Record<string, string>;
    welcomePrefix: string;
    storeOpen: string;
    storePaused: string;
    hourlyCapLabel: string;
    manageTabSub: string;
    stats: {
      newOrders: string;
      needsAttention: string;
      preparing: string;
      inProgress: string;
      ready: string;
      forPickup: string;
      orderVolume: string;
      activeCompleted: string;
    };
    inbox: {
      eyebrow: string;
      title: string;
      awaiting: string;
      acceptWithin: string;
      empty: string;
      reject: string;
      accept: string;
      confirmReject: string;
      back: string;
      soundOn: string;
      muted: string;
    };
    orders: {
      accept: string;
      startPreparing: string;
      markReady: string;
      inspect: string;
      close: string;
      reportDelay: string;
      rejectOrder: string;
    };
    products: {
      addProduct: string;
      importCsv: string;
      inStock: string;
      outOfStock: string;
      archived: string;
      saveProduct: string;
      archive: string;
      restore: string;
    };
    store: {
      pauseStore: string;
      reopenStore: string;
      openForOrders: string;
      temporarilyPaused: string;
      saveProfile: string;
      saveHours: string;
    };
  }
> = {
  en: {
    portalTitle: "Vendor Centre",
    tabs: {
      Overview: "Overview",
      Orders: "Orders",
      Products: "Products",
      Store: "Store",
      Payouts: "Payouts",
      Analytics: "Analytics",
      Onboarding: "Onboarding",
      Settings: "Settings",
    },
    welcomePrefix: "Welcome",
    storeOpen: "Store open",
    storePaused: "Store paused",
    hourlyCapLabel: "Hourly capacity",
    manageTabSub: "Manage your workspace and keep buyers updated.",
    stats: {
      newOrders: "New orders",
      needsAttention: "Needs attention",
      preparing: "Preparing",
      inProgress: "In progress",
      ready: "Ready",
      forPickup: "For rider pickup",
      orderVolume: "Order volume",
      activeCompleted: "active/completed",
    },
    inbox: {
      eyebrow: "Order inbox",
      title: "Needs action",
      awaiting: "Awaiting acceptance",
      acceptWithin: "Accept within",
      empty: "No orders awaiting acceptance right now.",
      reject: "Reject with reason",
      accept: "Accept order",
      confirmReject: "Confirm reject",
      back: "Back",
      soundOn: "Sound on",
      muted: "Muted",
    },
    orders: {
      accept: "Accept",
      startPreparing: "Start preparing",
      markReady: "Mark ready",
      inspect: "Inspect",
      close: "Close",
      reportDelay: "Report delay",
      rejectOrder: "Reject order",
    },
    products: {
      addProduct: "Add product",
      importCsv: "Import CSV",
      inStock: "In stock",
      outOfStock: "Out of stock",
      archived: "Archived",
      saveProduct: "Save product",
      archive: "Archive",
      restore: "Restore",
    },
    store: {
      pauseStore: "Pause store",
      reopenStore: "Reopen store",
      openForOrders: "Open for orders",
      temporarilyPaused: "Temporarily paused",
      saveProfile: "Save store profile",
      saveHours: "Save operating hours",
    },
  },
  fil: {
    portalTitle: "Sentro ng Tindahan",
    tabs: {
      Overview: "Buod",
      Orders: "Mga Order",
      Products: "Mga Produkto",
      Store: "Tindahan",
      Payouts: "Mga Bayad",
      Analytics: "Analitika",
      Onboarding: "Pagpaparehistro",
      Settings: "Mga Setting",
    },
    welcomePrefix: "Maligayang pagdating",
    storeOpen: "Bukas ang tindahan",
    storePaused: "Nakahinto muna",
    hourlyCapLabel: "Kapasidad kada oras",
    manageTabSub: "Pamahalaan ang iyong tindahan at i-update ang mga mamimili.",
    stats: {
      newOrders: "Bagong order",
      needsAttention: "Kailangang tugunan",
      preparing: "Inihahanda",
      inProgress: "Ginagawa",
      ready: "Handa na",
      forPickup: "Para sa pickup ng rider",
      orderVolume: "Kabuuang benta",
      activeCompleted: "aktibo/natapos",
    },
    inbox: {
      eyebrow: "Inbox ng order",
      title: "Kailangan ng aksyon",
      awaiting: "Naghihintay ng kumpirmasyon",
      acceptWithin: "Tanggapin sa loob ng",
      empty: "Walang bagong order na naghihintay ngayon.",
      reject: "Tanggihan",
      accept: "Tanggapin ang order",
      confirmReject: "Kumpirmahin ang pagtanggi",
      back: "Bumalik",
      soundOn: "May tunog",
      muted: "Naka-mute",
    },
    orders: {
      accept: "Tanggapin",
      startPreparing: "Simulang ihanda",
      markReady: "Handa na",
      inspect: "Tingnan",
      close: "Isara",
      reportDelay: "Iulat ang pagkaantala",
      rejectOrder: "Tanggihan ang order",
    },
    products: {
      addProduct: "Magdagdag ng produkto",
      importCsv: "Mag-import ng CSV",
      inStock: "May stock",
      outOfStock: "Ubos na ang stock",
      archived: "Naka-archive",
      saveProduct: "I-save ang produkto",
      archive: "I-archive",
      restore: "Ibalik",
    },
    store: {
      pauseStore: "Ihinto muna ang tindahan",
      reopenStore: "Buksan muli ang tindahan",
      openForOrders: "Bukas para sa mga order",
      temporarilyPaused: "Pansamantalang nakahinto",
      saveProfile: "I-save ang profile",
      saveHours: "I-save ang oras ng tindahan",
    },
  },
};
