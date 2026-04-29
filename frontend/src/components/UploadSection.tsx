"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Upload, Sparkles } from "lucide-react";

interface UploadSectionProps {
  onDesign: (image: File | null, style: string) => void;
  isLoading: boolean;
}

const STYLE_BADGES = ["Modern", "Boho", "Industrial", "Minimalist", "Scandi"];

export function UploadSection({ onDesign, isLoading }: UploadSectionProps) {
  const [selectedImage, setSelectedImage] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [stylePreference, setStylePreference] = useState("");
  const [isDragging, setIsDragging] = useState(false);

  const handleImageChange = (file: File) => {
    setSelectedImage(file);
    const reader = new FileReader();
    reader.onloadend = () => {
      setImagePreview(reader.result as string);
    };
    reader.readAsDataURL(file);
  };

  const onFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      handleImageChange(e.target.files[0]);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleImageChange(e.dataTransfer.files[0]);
    }
  };

  const removeImage = () => {
    setSelectedImage(null);
    setImagePreview(null);
  };

  return (
    <div className="w-full max-w-2xl mx-auto space-y-8 p-10 glass rounded-[2.5rem] relative overflow-hidden">
      {/* Decorative accent */}
      <div className="absolute -top-24 -right-24 w-48 h-48 bg-primary/10 rounded-full blur-3xl" />
      
      <div className="space-y-3 relative z-10">
        <h2 className="text-3xl font-serif font-bold tracking-tight text-foreground">Start Your Transformation</h2>
        <p className="text-muted-foreground/80 text-sm font-light tracking-wide">Upload a photo of your room and tell us your dream style.</p>
      </div>

      <div className="space-y-8 relative z-10">
        <div className="grid gap-4">
          <label className="text-[10px] font-bold uppercase tracking-[0.2em] text-primary/80">
            1. Upload Room Photo
          </label>
          
          {!imagePreview ? (
            <div 
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className={`relative group border border-white/10 rounded-3xl transition-all duration-500 h-64 flex flex-col items-center justify-center gap-4 cursor-pointer overflow-hidden bg-white/[0.02] hover:bg-white/[0.05]
                ${isDragging ? "ring-2 ring-primary/50 bg-white/10" : ""}`}
            >
              <input
                type="file"
                accept="image/*"
                onChange={onFileChange}
                className="absolute inset-0 opacity-0 cursor-pointer z-50 w-full h-full"
              />
              <div className="w-16 h-16 rounded-full bg-white/5 border border-white/10 shadow-inner flex items-center justify-center group-hover:scale-110 transition-transform duration-500">
                <Upload className="w-8 h-8 text-primary" />
              </div>
              <div className="text-center space-y-1">
                <p className="text-base font-medium text-foreground tracking-wide">Drop your room here</p>
                <p className="text-xs text-muted-foreground/60">High resolution recommended</p>
              </div>
            </div>
          ) : (
            <div className="relative group rounded-3xl overflow-hidden border border-white/10 aspect-video bg-zinc-900/50 shadow-2xl">
              <img src={imagePreview} className="w-full h-full object-cover opacity-90 group-hover:opacity-100 transition-opacity duration-500" alt="Preview" />
              <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center backdrop-blur-sm">
                <Button 
                  variant="destructive" 
                  size="sm" 
                  onClick={removeImage}
                  className="rounded-full h-12 w-12 p-0 bg-white text-black hover:bg-zinc-200"
                >
                  <Upload className="w-5 h-5 rotate-180" />
                </Button>
              </div>
              <Badge className="absolute top-4 left-4 bg-primary text-primary-foreground hover:bg-primary border-none shadow-lg px-4 py-1 font-bold">Image Locked</Badge>
            </div>
          )}
        </div>

        <div className="grid gap-4">
          <label className="text-[10px] font-bold uppercase tracking-[0.2em] text-primary/80">
            2. Choose Your Style
          </label>
          <div className="space-y-4">
            <Input
              placeholder="Describe your dream style..."
              value={stylePreference}
              onChange={(e) => setStylePreference(e.target.value)}
              className="h-16 rounded-2xl border-white/10 bg-white/[0.03] focus:bg-white/[0.06] focus:ring-primary/50 text-lg font-light tracking-wide placeholder:text-muted-foreground/30"
            />
            <div className="flex flex-wrap gap-2.5">
              {STYLE_BADGES.map((badge) => (
                <button
                  key={badge}
                  onClick={() => setStylePreference(badge)}
                  className={`px-6 py-2 rounded-full text-xs font-bold uppercase tracking-widest transition-all duration-300
                    ${stylePreference === badge 
                      ? "bg-primary text-primary-foreground shadow-lg shadow-primary/20 scale-105" 
                      : "bg-white/5 text-muted-foreground hover:text-foreground hover:bg-white/10 border border-white/5"}`}
                >
                  {badge}
                </button>
              ))}
            </div>
          </div>
        </div>

        <Button 
          className="w-full h-16 bg-primary hover:bg-primary/90 text-primary-foreground text-lg font-bold uppercase tracking-[0.2em] gap-3 rounded-2xl transition-all gold-glow active:scale-[0.98]"
          onClick={() => onDesign(selectedImage, stylePreference)}
          disabled={isLoading || !selectedImage || !stylePreference}
        >
          {isLoading ? (
            <div className="flex items-center gap-3">
              <div className="w-5 h-5 border-3 border-primary-foreground/30 border-t-primary-foreground rounded-full animate-spin" />
              Processing...
            </div>
          ) : (
            <>
              <Sparkles className="w-6 h-6" />
              Generate Design Plan
            </>
          )}
        </Button>
      </div>
    </div>
  );
}
