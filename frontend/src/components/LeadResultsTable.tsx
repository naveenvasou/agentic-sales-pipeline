import React from 'react';
import { Mail, Globe, CheckCircle, Building2, MapPin, Briefcase } from 'lucide-react';

interface Contact {
    email: string;
    person?: string;
    title?: string;
    verified?: boolean;
}

interface Company {
    name: string;
    domain: string;
    website?: string;
    industry?: string;
    location?: string;
    description?: string;
    contact?: Contact;
}

interface LeadResultsTableProps {
    companies: Company[];
    total?: number;
}

export const LeadResultsTable: React.FC<LeadResultsTableProps> = ({ companies, total }) => {
    if (!companies || companies.length === 0) {
        return (
            <div className="text-center py-8 text-muted-foreground">
                No leads found
            </div>
        );
    }

    return (
        <div className="w-full space-y-4">
            {/* Header */}
            <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold flex items-center gap-2">
                    <Building2 size={20} className="text-primary" />
                    Lead Research Results
                </h3>
                <span className="text-sm text-muted-foreground">
                    {total || companies.length} {companies.length === 1 ? 'company' : 'companies'} found
                </span>
            </div>

            {/* Table */}
            <div className="border border-border/50 rounded-lg overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead>
                            <tr className="bg-muted/30 border-b border-border/50">
                                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                                    Company
                                </th>
                                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                                    Industry & Location
                                </th>
                                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                                    Contact Person
                                </th>
                                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                                    Email
                                </th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-border/50">
                            {companies.map((company, index) => (
                                <tr key={index} className="hover:bg-muted/20 transition-colors">
                                    {/* Company Info */}
                                    <td className="px-4 py-4">
                                        <div className="flex flex-col gap-1">
                                            <div className="font-medium text-foreground">
                                                {company.name}
                                            </div>
                                            {company.website && (
                                                <a
                                                    href={company.website}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="text-xs text-primary hover:underline flex items-center gap-1"
                                                >
                                                    <Globe size={12} />
                                                    {company.domain}
                                                </a>
                                            )}
                                            {company.description && (
                                                <p className="text-xs text-muted-foreground line-clamp-2">
                                                    {company.description}
                                                </p>
                                            )}
                                        </div>
                                    </td>

                                    {/* Industry & Location */}
                                    <td className="px-4 py-4">
                                        <div className="flex flex-col gap-1 text-sm">
                                            {company.industry && (
                                                <div className="flex items-center gap-1 text-muted-foreground">
                                                    <Briefcase size={14} />
                                                    <span>{company.industry}</span>
                                                </div>
                                            )}
                                            {company.location && (
                                                <div className="flex items-center gap-1 text-muted-foreground">
                                                    <MapPin size={14} />
                                                    <span>{company.location}</span>
                                                </div>
                                            )}
                                        </div>
                                    </td>

                                    {/* Contact Person */}
                                    <td className="px-4 py-4">
                                        {company.contact ? (
                                            <div className="flex flex-col gap-1">
                                                <div className="font-medium text-sm flex items-center gap-1">
                                                    {company.contact.person || 'N/A'}
                                                    {company.contact.verified && (
                                                        <CheckCircle size={14} className="text-green-500" />
                                                    )}
                                                </div>
                                                {company.contact.title && (
                                                    <div className="text-xs text-muted-foreground">
                                                        {company.contact.title}
                                                    </div>
                                                )}
                                            </div>
                                        ) : (
                                            <span className="text-sm text-muted-foreground">No contact</span>
                                        )}
                                    </td>

                                    {/* Email */}
                                    <td className="px-4 py-4">
                                        {company.contact?.email ? (
                                            <a
                                                href={`mailto:${company.contact.email}`}
                                                className="text-sm text-primary hover:underline flex items-center gap-1"
                                            >
                                                <Mail size={14} />
                                                {company.contact.email}
                                            </a>
                                        ) : (
                                            <span className="text-sm text-muted-foreground">N/A</span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
};
