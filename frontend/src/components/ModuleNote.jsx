import { Info } from "lucide-react";

export default function ModuleNote({ about, dataSource, instructions }) {
  return (
    <div className="mb-6 rounded-xl border border-blue-200 bg-gradient-to-r from-blue-50 to-indigo-50 p-5">
      <div className="flex items-start gap-3">
        <div className="p-2 rounded-lg bg-blue-100 shrink-0 mt-0.5">
          <Info size={18} className="text-blue-600" />
        </div>
        <div className="space-y-3 text-sm leading-relaxed">
          <div>
            <h4 className="font-semibold text-blue-900 mb-1">About this module</h4>
            <p className="text-gray-700">{about}</p>
          </div>
          <div>
            <h4 className="font-semibold text-blue-900 mb-1">Data source</h4>
            <p className="text-gray-700">{dataSource}</p>
          </div>
          <div>
            <h4 className="font-semibold text-blue-900 mb-1">How to use</h4>
            <p className="text-gray-700">{instructions}</p>
          </div>
        </div>
      </div>
    </div>
  );
}
