"use client";

import { useState, useEffect } from "react";
import { FurnitureItem } from "@/types/furniture";
import { FurnitureCard } from "@/components/FurnitureCard";
import { UploadSection } from "@/components/UploadSection";
import { Skeleton } from "@/components/ui/skeleton";
import { Sparkles, ArrowLeft } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const MOCK_DATA: FurnitureItem[] = [
  {
    item_name: "LANDSKRONA",
    category: "Sofa",
    price: 3995,
    placement: "In Zone 5, main wall as the focal point",
    friendly_placement: "Against the main wall",
    justification: "Fits the spatial constraints while maintaining the requested aesthetic with its clean lines and premium feel.",
    image_url: "https://www.ikea.com/il/he/images/products/landskrona-3-seat-sofa-gunnared-dark-grey-wood__0602115_pe680184_s5.jpg?f=xl",
    product_url: "https://www.ikea.com/il/he/p/landskrona-3-seat-sofa-gunnared-dark-grey-wood-s59270311/"
  },
  {
    item_name: "STOCKHOLM",
    category: "Coffee table",
    price: 995,
    placement: "In Zone 5, centered in front of the sofa",
    friendly_placement: "To the left of the sofa",
    justification: "The walnut veneer adds warmth and a natural touch that balances the modern sofa perfectly.",
    image_url: "https://www.ikea.com/il/he/images/products/stockholm-coffee-table-walnut-veneer__0181245_pe332924_s5.jpg?f=xl",
    product_url: "https://www.ikea.com/il/he/p/stockholm-coffee-table-walnut-veneer-70239710/"
  },
  {
    item_name: "STRÖG",
    category: "Carpet",
    price: 450,
    placement: "In Zone 5, spanning under the sofa and table",
    friendly_placement: "Under the sofa and table",
    justification: "A jute rug adds texture and a cozy 'Scandi' feel to the entire arrangement.",
    image_url: "https://www.ikea.com/il/he/images/products/stroeg-rug-flatwoven-natural__1062489_pe850843_s5.jpg?f=xl",
    product_url: "https://www.ikea.com/il/he/p/stroeg-rug-flatwoven-natural-00527376/"
  }
];

import { motion } from "framer-motion";

const LOADING_MESSAGES = [
  "Scanning IKEA catalog...",
  "Analyzing room layout...",
  "Matching styles & textures...",
  "Finalizing your design..."
];

export default function Home() {
  const [items, setItems] = useState<FurnitureItem[] | null>(null);
  const [visualizedImage, setVisualizedImage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [currentMessageIndex, setCurrentMessageIndex] = useState(0);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [currentStyle, setCurrentStyle] = useState("");
  const [originalFile, setOriginalFile] = useState<File | null>(null);
  const [isVisualizing, setIsVisualizing] = useState(false);

  // Cycle through loading messages
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isLoading) {
      interval = setInterval(() => {
        setCurrentMessageIndex((prev) => (prev + 1) % LOADING_MESSAGES.length);
      }, 1500);
    } else {
      setCurrentMessageIndex(0);
    }
    return () => clearInterval(interval);
  }, [isLoading]);

  const handleDesign = async (image: File | null, style: string) => {
    if (!image) return;
    
    // Create preview for reference card
    const previewUrl = URL.createObjectURL(image);
    setImagePreview(previewUrl);
    setCurrentStyle(style);
    setOriginalFile(image);
    
    setIsLoading(true);
    setItems(null);
    setVisualizedImage(null);

    const formData = new FormData();
    formData.append("file", image);
    formData.append("style", style);

    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/design`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Server response was not ok");
      }

      const data = await response.json();
      
      const plan = data.design_plan;
      setItems(plan.items);
      
    } catch (error) {
      console.error("Design generation failed:", error);
      alert("Server is resting, please try again later.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleVisualize = async () => {
    if (!originalFile || !items) return;
    setIsVisualizing(true);
    
    const formData = new FormData();
    formData.append("file", originalFile);
    formData.append("plan", JSON.stringify(items));
    
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/visualize`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Server response was not ok");
      }

      const data = await response.json();
      setVisualizedImage(data.visualized_image);
      
    } catch (error) {
      console.error("Visualization failed:", error);
      alert("Visualization failed. Please try again.");
    } finally {
      setIsVisualizing(false);
    }
  };

  const handleReset = () => {
    setItems(null);
    setVisualizedImage(null);
    setOriginalFile(null);
    if (imagePreview) {
      URL.revokeObjectURL(imagePreview);
      setImagePreview(null);
    }
  };

  return (
    <main className="min-h-screen">
      {/* Header */}
      <header className="sticky top-0 z-50 w-full glass border-b border-white/10">
        <div className="container mx-auto px-4 h-20 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center shadow-lg shadow-primary/20">
              <Sparkles className="w-6 h-6 text-primary-foreground" />
            </div>
            <h1 className="text-2xl font-serif font-bold tracking-tight text-foreground">AI Home Designer</h1>
          </div>
          <nav className="hidden md:flex gap-8">
            <a href="#" className="text-sm font-medium hover:text-primary transition-colors tracking-wide">How it works</a>
            <a href="#" className="text-sm font-medium hover:text-primary transition-colors tracking-wide">Gallery</a>
            <a href="#" className="text-sm font-medium hover:text-primary transition-colors tracking-wide">About</a>
          </nav>
        </div>
      </header>

      <div className="container mx-auto px-4 py-12 md:py-20 relative z-10">
        {!items && !isLoading && (
          <motion.div 
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 1.2, ease: "easeOut" }}
            className="flex flex-col items-center text-center space-y-10"
          >
            <div className="max-w-5xl space-y-6">
              <span className="text-primary font-bold tracking-[0.3em] uppercase text-xs">Transform Your Space with AI Precision</span>
              <h2 className="text-5xl md:text-7xl lg:text-8xl font-serif font-bold tracking-tight text-foreground leading-[1.1]">
                Reimagine Your Space <span className="italic text-primary">with AI.</span>
              </h2>
              <p className="text-xl md:text-2xl text-muted-foreground/80 max-w-2xl mx-auto font-light leading-relaxed">
                Upload a photo, choose a style, and let our AI interior designer curate the perfect IKEA-inspired plan for you.
              </p>
            </div>
            <UploadSection onDesign={handleDesign} isLoading={isLoading} />
          </motion.div>
        )}

        {isLoading && (
          <div className="space-y-12">
            <div className="max-w-2xl mx-auto text-center space-y-6">
              <div className="flex flex-col items-center gap-4">
                <div className="w-12 h-12 border-4 border-zinc-200 border-t-zinc-900 rounded-full animate-spin" />
                <h2 className="text-3xl font-bold text-foreground transition-all duration-500">
                  {LOADING_MESSAGES[currentMessageIndex]}
                </h2>
              </div>
              <p className="text-muted-foreground">Our AI is scanning layout, lighting, and textures to find the best furniture matches.</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {[1, 2, 3].map((i) => (
                <div key={i} className="space-y-4">
                  <Skeleton className="aspect-square w-full rounded-2xl" />
                  <div className="space-y-2">
                    <Skeleton className="h-6 w-3/4" />
                    <Skeleton className="h-4 w-1/2" />
                  </div>
                  <div className="space-y-2 pt-4">
                    <Skeleton className="h-4 w-full" />
                    <Skeleton className="h-4 w-5/6" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {items && !isLoading && (
          <div className="space-y-10 animate-in fade-in duration-500">
            <div className="flex flex-col lg:flex-row gap-10">
              {/* Reference Card - Sidebar on desktop, top on mobile */}
              <div className="lg:w-1/4 shrink-0">
                <div className="sticky top-24 space-y-4">
                  <div className="p-1 bg-white dark:bg-zinc-900 rounded-2xl border border-zinc-200 dark:border-zinc-800 shadow-sm overflow-hidden">
                    <div className="aspect-[4/3] relative rounded-xl overflow-hidden bg-zinc-100">
                      {imagePreview && (
                        <img 
                          src={imagePreview} 
                          alt="Original Room" 
                          className="object-cover w-full h-full"
                        />
                      )}
                      <div className="absolute top-2 left-2">
                        <Badge className="bg-black/60 backdrop-blur-md text-white border-none">Original Room</Badge>
                      </div>
                    </div>
                  </div>
                  <div className="px-2">
                    <h3 className="font-bold text-lg capitalize">Targeting: {currentStyle}</h3>
                    <p className="text-sm text-muted-foreground leading-relaxed">
                      Recommendations chosen to maximize natural light and spatial flow based on this layout.
                    </p>
                  </div>
                </div>
              </div>

              {/* Main Content */}
              <div className="flex-grow space-y-8">
                <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-zinc-200 dark:border-zinc-800 pb-6">
                  <div className="space-y-2">
                    <Button 
                      variant="ghost" 
                      size="sm" 
                      onClick={handleReset} 
                      className="mb-2 text-muted-foreground hover:text-foreground pl-0"
                    >
                      <ArrowLeft className="w-4 h-4 mr-2" />
                      Start over
                    </Button>
                    <h2 className="text-3xl font-bold text-foreground tracking-tight">Your Custom Design Plan</h2>
                  </div>
                  <div className="bg-zinc-100 dark:bg-zinc-800 px-4 py-2 rounded-full text-sm font-medium text-zinc-600 dark:text-zinc-400">
                    {items.length} Items Recommended
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
                  {items.map((item, index) => (
                    <div key={index} className="animate-in fade-in slide-in-from-bottom-8 duration-700 delay-150" style={{ animationDelay: `${index * 150}ms` }}>
                      <FurnitureCard item={item} />
                    </div>
                  ))}
                </div>
              </div>
            </div>
            
            {/* Visualizer Preview */}
            <div className="mt-20 p-8 md:p-12 bg-zinc-900 rounded-[2.5rem] overflow-hidden relative">
              <div className="relative z-10 grid md:grid-cols-2 gap-12 items-center">
                <div className="space-y-6">
                  <Badge className="bg-zinc-100 text-zinc-900 hover:bg-zinc-200 border-none px-4 py-1 text-sm">Vision Engine</Badge>
                  <h3 className="text-3xl md:text-5xl font-bold text-white leading-tight">See it in your room</h3>
                  <p className="text-zinc-400 text-lg">
                    {visualizedImage 
                      ? "Our multimodal AI has rendered your choices directly onto your uploaded photo."
                      : "Ready to see how these items look in your actual room? Our AI will composite the furniture exactly where it belongs."}
                  </p>
                  
                  {!visualizedImage && !isVisualizing && (
                    <Button 
                      size="lg" 
                      onClick={handleVisualize}
                      className="bg-white text-zinc-900 hover:bg-zinc-100 rounded-full h-14 px-8 text-lg font-bold w-full md:w-auto"
                    >
                      <Sparkles className="w-5 h-5 mr-2" />
                      Love it! Generate Visualization
                    </Button>
                  )}

                  {visualizedImage && (
                    <a href={`data:image/png;base64,${visualizedImage}`} download="ai-design-plan.png">
                      <Button size="lg" className="bg-white text-zinc-900 hover:bg-zinc-100 rounded-full h-14 px-8 text-lg font-bold">
                        Download Rendering
                      </Button>
                    </a>
                  )}
                </div>
                <div className="relative aspect-video bg-zinc-800 rounded-2xl border border-zinc-700 shadow-2xl flex items-center justify-center overflow-hidden">
                   {visualizedImage ? (
                      <img 
                        src={`data:image/png;base64,${visualizedImage}`} 
                        alt="AI Design Rendering" 
                        className="absolute inset-0 object-cover w-full h-full"
                      />
                   ) : isVisualizing ? (
                     <div className="relative z-20 text-white/50 flex flex-col items-center">
                        <div className="w-10 h-10 border-4 border-zinc-600 border-t-white rounded-full animate-spin mb-4" />
                        <span className="font-medium tracking-widest uppercase text-xs">Processing Visualization...</span>
                     </div>
                   ) : (
                     <div className="relative z-20 text-white/50 flex flex-col items-center opacity-50">
                        <Sparkles className="w-12 h-12 mb-2" />
                        <span className="font-medium tracking-widest uppercase text-xs text-center px-4">Waiting for your approval to start rendering</span>
                     </div>
                   )}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      <footer className="mt-20 border-t border-zinc-200 dark:border-zinc-800 py-12 bg-white dark:bg-zinc-900">
        <div className="container mx-auto px-4 text-center space-y-4">
          <p className="text-sm text-muted-foreground">© 2026 AI Home Designer. Not affiliated with Inter IKEA Systems B.V.</p>
          <div className="flex justify-center gap-6 text-sm font-medium text-zinc-500">
            <a href="#" className="hover:text-zinc-900 transition-colors">Privacy Policy</a>
            <a href="#" className="hover:text-zinc-900 transition-colors">Terms of Service</a>
            <a href="#" className="hover:text-zinc-900 transition-colors">Contact</a>
          </div>
        </div>
      </footer>
    </main>
  );
}
