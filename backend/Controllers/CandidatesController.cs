using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using CandidateSearch.Api.Data;
using CandidateSearch.Api.Dtos;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace CandidateSearch.Api.Controllers;

[ApiController]
[Authorize]
[Route("api/candidates")]
public sealed class CandidatesController : ControllerBase
{
    private readonly CandidateRepository _repo;

    public CandidatesController(CandidateRepository repo)
    {
        _repo = repo;
    }

    [HttpGet("search")]
    public async Task<IActionResult> Search([FromQuery] CandidateSearchQuery query)
    {
        var userIdClaim = User.FindFirstValue(ClaimTypes.NameIdentifier)
            ?? User.FindFirstValue(JwtRegisteredClaimNames.Sub);
        var tenantIdClaim = User.FindFirstValue("tenant_id");

        if (!long.TryParse(userIdClaim, out var currentUserId) ||
            !long.TryParse(tenantIdClaim, out var tenantId))
        {
            return Unauthorized(new { message = "Invalid token claims." });
        }

        var result = await _repo.SearchAsync(tenantId, currentUserId, query);
        return Ok(result);
    }
}
