import { FurnitureItem } from "@/types/furniture";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { MapPin, Info, ExternalLink } from "lucide-react";

interface FurnitureCardProps {
  item: FurnitureItem;
}

export function FurnitureCard({ item }: FurnitureCardProps) {
  return (
    <Card className="overflow-hidden flex flex-col h-full transition-all hover:shadow-lg border-zinc-200 dark:border-zinc-800">
      <div className="relative aspect-square w-full overflow-hidden bg-zinc-100">
        <img
          src={item.image_url}
          alt={item.item_name}
          className="object-cover w-full h-full transition-transform hover:scale-105"
        />
      </div>
      <CardHeader className="p-4 pb-2">
        <div className="flex justify-between items-start gap-2">
          <CardTitle className="text-xl font-bold text-foreground truncate">
            {item.item_name}
          </CardTitle>
          <Badge variant="secondary" className="bg-zinc-100 text-zinc-800 font-medium whitespace-nowrap">
            {item.category}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="p-4 pt-0 flex-grow space-y-4">
        <div className="flex flex-col gap-2">
          <label className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground">Placement</label>
          <div className="flex items-start gap-2">
            <MapPin className="w-4 h-4 mt-1 shrink-0 text-zinc-400" />
            <Badge variant="outline" className="text-xs font-semibold border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900 px-3 py-1 rounded-lg">
              {item.friendly_placement}
            </Badge>
          </div>
        </div>
        
        <div className="flex flex-col gap-2">
          <label className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground">Designer Note</label>
          <div className="flex items-start gap-2">
            <Info className="w-4 h-4 mt-0.5 shrink-0 text-zinc-400" />
            <p className="text-sm text-muted-foreground leading-relaxed italic">
              &ldquo;{item.justification}&rdquo;
            </p>
          </div>
        </div>

        {item.price && (
          <div className="pt-2 flex items-baseline gap-1">
            <span className="text-2xl font-black tracking-tighter text-foreground">{item.price.toLocaleString()}</span>
            <span className="text-xs font-bold text-muted-foreground">ILS</span>
          </div>
        )}
      </CardContent>
      <CardFooter className="p-4 pt-0">
        <Button 
          variant="default"
          className="w-full h-12 bg-zinc-900 hover:bg-zinc-800 text-white dark:bg-zinc-50 dark:text-zinc-900 dark:hover:bg-zinc-200 transition-all font-bold rounded-xl shadow-md"
          onClick={() => window.open(item.product_url || "#", "_blank", "noopener,noreferrer")}
        >
          View on IKEA
          <ExternalLink className="w-4 h-4 ml-2 opacity-70" />
        </Button>
      </CardFooter>
    </Card>
  );
}
