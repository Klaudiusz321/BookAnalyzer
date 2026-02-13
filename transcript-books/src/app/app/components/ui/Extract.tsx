'use client';
import React from "react";
import { Button } from "@/components/ui/button";

interface ExtractProps {
  onClick?: () => void;
}

export default function Extract({ onClick }: ExtractProps){
    return(
        <Button  
            className="bg-gradient-to-br from-yellow-400 to-yellow-600"
            onClick={onClick}
        >
            Get a summary of most important concepts
        </Button>
    );
}